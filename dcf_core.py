#!/usr/bin/env python3
"""Shared DCF logic and live ticker data retrieval."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import pandas as pd
import yfinance as yf


RISK_FREE_RATE = 0.0425
EQUITY_RISK_PREMIUM = 0.055


@dataclass
class CompanySnapshot:
    ticker: str
    company: str
    current_price: float | None
    starting_fcf: float
    net_cash: float
    shares_outstanding: float
    growth_rate: float
    discount_rate: float
    years: int
    exit_multiple: float
    growth_sensitivity: list[float]
    discount_sensitivity: list[float]
    source_notes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def round_if_number(value: float | None, digits: int = 2) -> float | None:
    if value is None:
        return None
    return round(float(value), digits)


def to_billions(value: float | int | None) -> float | None:
    if value is None:
        return None
    return float(value) / 1_000_000_000


def first_numeric(series: pd.Series) -> float | None:
    for value in series.tolist():
        if pd.notna(value):
            return float(value)
    return None


def extract_fcf_series(cashflow: pd.DataFrame) -> list[float]:
    if cashflow is None or cashflow.empty or "Free Cash Flow" not in cashflow.index:
        return []
    series = cashflow.loc["Free Cash Flow"].dropna()
    return [float(value) for value in series.tolist() if pd.notna(value)]


def infer_growth_rate(fcf_series: list[float], info: dict[str, Any]) -> tuple[float, str]:
    candidates: list[float] = []
    notes: list[str] = []

    positive_values = [value for value in fcf_series[:4] if value and value > 0]
    if len(positive_values) >= 2:
        latest = positive_values[0]
        oldest = positive_values[-1]
        periods = len(positive_values) - 1
        cagr = (latest / oldest) ** (1 / periods) - 1
        candidates.append(cagr)
        notes.append("historical FCF CAGR")

    revenue_growth = info.get("revenueGrowth")
    earnings_growth = info.get("earningsGrowth") or info.get("earningsQuarterlyGrowth")
    operating_growth_candidates = [
        growth for growth in [revenue_growth, earnings_growth]
        if growth is not None and 0 < float(growth) <= 0.30
    ]
    if operating_growth_candidates:
        operating_growth = sum(float(growth) for growth in operating_growth_candidates) / len(operating_growth_candidates)
        candidates.append(min(operating_growth, 0.18))
        notes.append("recent revenue / earnings growth")

    if candidates:
        rate = clamp(sum(candidates) / len(candidates), 0.05, 0.15)
        return rate, f"Growth rate estimated from {', '.join(notes)}."
    return 0.08, "Growth rate defaulted to 8.0% because historical FCF data was limited."


def infer_discount_rate(beta: float | None) -> tuple[float, str]:
    if beta is not None and beta > 0:
        rate = RISK_FREE_RATE + beta * EQUITY_RISK_PREMIUM
        rate = clamp(rate, 0.07, 0.13)
        return rate, "Discount rate estimated with a simple CAPM-style formula using beta."
    return 0.10, "Discount rate defaulted to 10.0% because beta was unavailable."


def infer_exit_multiple(enterprise_value: float | None, starting_fcf_dollars: float) -> tuple[float, str]:
    if enterprise_value and starting_fcf_dollars > 0:
        implied_multiple = enterprise_value / starting_fcf_dollars
        implied_multiple = clamp(implied_multiple, 10.0, 30.0)
        return round(implied_multiple, 1), "Exit multiple estimated from current EV / FCF."
    return 20.0, "Exit multiple defaulted to 20.0x because enterprise value data was unavailable."


def fetch_company_snapshot(ticker: str) -> CompanySnapshot:
    normalized_ticker = ticker.strip().upper()
    if not normalized_ticker:
        raise ValueError("Ticker is required.")

    stock = yf.Ticker(normalized_ticker)
    info = stock.info or {}
    cashflow = stock.cashflow
    fcf_series = extract_fcf_series(cashflow)

    starting_fcf_dollars = first_numeric(cashflow.loc["Free Cash Flow"]) if (
        cashflow is not None and not cashflow.empty and "Free Cash Flow" in cashflow.index
    ) else None
    if starting_fcf_dollars is None:
        starting_fcf_dollars = info.get("freeCashflow")

    if starting_fcf_dollars is None:
        raise ValueError(f"Unable to retrieve free cash flow for ticker '{normalized_ticker}'.")

    shares_outstanding = to_billions(info.get("sharesOutstanding"))
    if shares_outstanding is None or shares_outstanding <= 0:
        raise ValueError(f"Unable to retrieve shares outstanding for ticker '{normalized_ticker}'.")

    total_cash = info.get("totalCash")
    total_debt = info.get("totalDebt")
    net_cash_dollars = (total_cash or 0) - (total_debt or 0)

    growth_rate, growth_note = infer_growth_rate(fcf_series, info)
    discount_rate, discount_note = infer_discount_rate(info.get("beta"))
    exit_multiple, exit_note = infer_exit_multiple(info.get("enterpriseValue"), float(starting_fcf_dollars))

    company = info.get("shortName") or info.get("longName") or normalized_ticker
    current_price = info.get("currentPrice") or info.get("regularMarketPrice") or info.get("previousClose")

    notes = [
        "Starting FCF uses the latest available annual Free Cash Flow from Yahoo Finance.",
        "Net cash is calculated as total cash minus total debt.",
        growth_note,
        discount_note,
        exit_note,
    ]

    return CompanySnapshot(
        ticker=normalized_ticker,
        company=company,
        current_price=round_if_number(current_price, 2),
        starting_fcf=round(float(starting_fcf_dollars) / 1_000_000_000, 2),
        net_cash=round(net_cash_dollars / 1_000_000_000, 2),
        shares_outstanding=round(shares_outstanding, 2),
        growth_rate=round(growth_rate * 100, 2),
        discount_rate=round(discount_rate * 100, 2),
        years=10,
        exit_multiple=round(exit_multiple, 2),
        growth_sensitivity=[8, 10, 12, 14, 16],
        discount_sensitivity=[8, 9, 10, 11, 12],
        source_notes=notes,
    )


def parse_percent_list(raw: str) -> list[float]:
    return [float(item.strip()) / 100 for item in raw.split(",") if item.strip()]


def project_fcfs(starting_fcf: float, growth_rate: float, years: int) -> list[float]:
    return [starting_fcf * (1 + growth_rate) ** year for year in range(1, years + 1)]


def discounted_cash_flows(cash_flows: list[float], discount_rate: float) -> list[float]:
    return [fcf / (1 + discount_rate) ** year for year, fcf in enumerate(cash_flows, start=1)]


def dcf_value(
    starting_fcf: float,
    growth_rate: float,
    discount_rate: float,
    years: int,
    exit_multiple: float,
    net_cash: float,
    shares_outstanding: float,
    current_price: float | None = None,
) -> dict[str, float | None | list[float]]:
    projected_fcfs = project_fcfs(starting_fcf, growth_rate, years)
    pv_fcfs = discounted_cash_flows(projected_fcfs, discount_rate)
    terminal_fcf = projected_fcfs[-1]
    terminal_value = terminal_fcf * exit_multiple
    pv_terminal_value = terminal_value / (1 + discount_rate) ** years
    enterprise_value = sum(pv_fcfs) + pv_terminal_value
    equity_value = enterprise_value + net_cash
    fair_value_per_share = equity_value / shares_outstanding
    terminal_weight = pv_terminal_value / enterprise_value if enterprise_value else 0
    upside = ((fair_value_per_share / current_price) - 1) if current_price else None

    return {
        "projected_fcfs": projected_fcfs,
        "pv_fcfs": pv_fcfs,
        "terminal_fcf": terminal_fcf,
        "pv_fcf_total": sum(pv_fcfs),
        "pv_terminal_value": pv_terminal_value,
        "enterprise_value": enterprise_value,
        "equity_value": equity_value,
        "fair_value_per_share": fair_value_per_share,
        "terminal_weight": terminal_weight,
        "upside": upside,
    }


def build_sensitivity_table(
    starting_fcf: float,
    years: int,
    exit_multiple: float,
    net_cash: float,
    shares_outstanding: float,
    growth_rates: list[float],
    discount_rates: list[float],
) -> list[list[float]]:
    table: list[list[float]] = []
    for growth in growth_rates:
        row: list[float] = []
        for discount in discount_rates:
            result = dcf_value(
                starting_fcf=starting_fcf,
                growth_rate=growth,
                discount_rate=discount,
                years=years,
                exit_multiple=exit_multiple,
                net_cash=net_cash,
                shares_outstanding=shares_outstanding,
            )
            row.append(float(result["fair_value_per_share"]))
        table.append(row)
    return table
