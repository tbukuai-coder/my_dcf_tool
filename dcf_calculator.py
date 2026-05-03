#!/usr/bin/env python3
"""Ticker-first DCF calculator with live data defaults and analyst overrides."""

from __future__ import annotations

import argparse

from dcf_core import build_sensitivity_table, dcf_value, fetch_company_snapshot, parse_percent_list


def fmt_billions(value: float) -> str:
    return f"${value:,.1f}B"


def fmt_share_value(value: float) -> str:
    return f"${round(value):,}"


def fmt_percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def render_metric_table(metrics: list[tuple[str, str]]) -> str:
    left_width = max(len(label) for label, _ in metrics)
    right_width = max(len(value) for _, value in metrics)
    border = f"┌{'─' * (left_width + 2)}┬{'─' * (right_width + 2)}┐"
    middle = f"├{'─' * (left_width + 2)}┼{'─' * (right_width + 2)}┤"
    bottom = f"└{'─' * (left_width + 2)}┴{'─' * (right_width + 2)}┘"

    rows = [border]
    for index, (label, value) in enumerate(metrics):
        rows.append(f"│ {label.ljust(left_width)} │ {value.rjust(right_width)} │")
        if index != len(metrics) - 1:
            rows.append(middle)
    rows.append(bottom)
    return "\n".join(rows)


def render_sensitivity_table(
    starting_fcf: float,
    years: int,
    exit_multiple: float,
    net_cash: float,
    shares_outstanding: float,
    growth_rates: list[float],
    discount_rates: list[float],
) -> str:
    header = ["Growth \\ Discount"] + [f"{round(rate * 100)}%" for rate in discount_rates]
    raw_rows = build_sensitivity_table(
        starting_fcf=starting_fcf,
        years=years,
        exit_multiple=exit_multiple,
        net_cash=net_cash,
        shares_outstanding=shares_outstanding,
        growth_rates=growth_rates,
        discount_rates=discount_rates,
    )
    rows = [
        [f"{round(growth * 100)}%"] + [fmt_share_value(value) for value in row]
        for growth, row in zip(growth_rates, raw_rows)
    ]

    widths = [max(len(str(row[col])) for row in [header] + rows) for col in range(len(header))]

    def make_border(left: str, mid: str, right: str) -> str:
        return left + mid.join("─" * (width + 2) for width in widths) + right

    def make_row(row: list[str]) -> str:
        return "│ " + " │ ".join(str(cell).ljust(widths[index]) for index, cell in enumerate(row)) + " │"

    lines = [make_border("┌", "┬", "┐"), make_row(header), make_border("├", "┼", "┤")]
    for index, row in enumerate(rows):
        lines.append(make_row(row))
        lines.append(make_border("├", "┼", "┤") if index != len(rows) - 1 else make_border("└", "┴", "┘"))
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Calculate a discounted cash flow valuation from a stock ticker.")
    parser.add_argument("--ticker", required=True, help="Ticker to retrieve live company data for.")
    parser.add_argument("--company", help="Optional manual company name override.")
    parser.add_argument("--starting-fcf", type=float, help="Manual starting free cash flow override in billions.")
    parser.add_argument("--growth-rate", type=float, help="Manual annual FCF growth rate override in percent.")
    parser.add_argument("--discount-rate", type=float, help="Manual discount rate / WACC override in percent.")
    parser.add_argument("--years", type=int, help="Forecast period override in years.")
    parser.add_argument("--exit-multiple", type=float, help="Manual terminal value exit multiple override.")
    parser.add_argument("--net-cash", type=float, help="Manual net cash override in billions.")
    parser.add_argument("--shares-outstanding", type=float, help="Manual shares outstanding override in billions.")
    parser.add_argument(
        "--growth-sensitivity",
        help="Comma-separated growth rates in percent for the sensitivity table.",
    )
    parser.add_argument(
        "--discount-sensitivity",
        help="Comma-separated discount rates in percent for the sensitivity table.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    snapshot = fetch_company_snapshot(args.ticker)

    company = args.company or snapshot.company
    starting_fcf = args.starting_fcf if args.starting_fcf is not None else snapshot.starting_fcf
    growth_rate_percent = args.growth_rate if args.growth_rate is not None else snapshot.growth_rate
    discount_rate_percent = args.discount_rate if args.discount_rate is not None else snapshot.discount_rate
    years = args.years if args.years is not None else snapshot.years
    exit_multiple = args.exit_multiple if args.exit_multiple is not None else snapshot.exit_multiple
    net_cash = args.net_cash if args.net_cash is not None else snapshot.net_cash
    shares_outstanding = (
        args.shares_outstanding if args.shares_outstanding is not None else snapshot.shares_outstanding
    )
    growth_sensitivity = parse_percent_list(args.growth_sensitivity) if args.growth_sensitivity else [
        rate / 100 for rate in snapshot.growth_sensitivity
    ]
    discount_sensitivity = parse_percent_list(args.discount_sensitivity) if args.discount_sensitivity else [
        rate / 100 for rate in snapshot.discount_sensitivity
    ]

    results = dcf_value(
        starting_fcf=starting_fcf,
        growth_rate=growth_rate_percent / 100,
        discount_rate=discount_rate_percent / 100,
        years=years,
        exit_multiple=exit_multiple,
        net_cash=net_cash,
        shares_outstanding=shares_outstanding,
        current_price=snapshot.current_price,
    )

    metrics = [
        (f"PV of FCF ({years}yr)", fmt_billions(float(results["pv_fcf_total"]))),
        ("PV of Terminal Value", fmt_billions(float(results["pv_terminal_value"]))),
        ("Enterprise Value", fmt_billions(float(results["enterprise_value"]))),
        ("Equity Value", fmt_billions(float(results["equity_value"]))),
        ("Fair Value Per Share", f"~{fmt_share_value(float(results['fair_value_per_share']))}"),
    ]
    if snapshot.current_price is not None and results["upside"] is not None:
        metrics.append(("Upside / Downside vs Price", fmt_percent(float(results["upside"]))))

    print(f"{snapshot.ticker} DCF Valuation ({company})\n")
    print("Auto-loaded from ticker:")
    print(f"- Ticker: {snapshot.ticker}")
    if snapshot.current_price is not None:
        print(f"- Current price: ${snapshot.current_price:,.2f}")
    for note in snapshot.source_notes:
        print(f"- {note}")

    print("\nActive assumptions:")
    print(f"- Starting FCF: {fmt_billions(starting_fcf)}")
    print(f"- Discount rate (WACC): {discount_rate_percent:.1f}%")
    print(f"- FCF growth: {growth_rate_percent:.1f}% for {years} years")
    print(f"- Exit multiple: {exit_multiple:.1f}x terminal FCF")
    print(f"- Net cash: {fmt_billions(net_cash)}")
    print(f"- Shares outstanding: {shares_outstanding:.2f}B")
    print("\nResult\n")
    print(render_metric_table(metrics))
    print("\nSensitivity Table (Fair Value / Share)\n")
    print(
        render_sensitivity_table(
            starting_fcf=starting_fcf,
            years=years,
            exit_multiple=exit_multiple,
            net_cash=net_cash,
            shares_outstanding=shares_outstanding,
            growth_rates=growth_sensitivity,
            discount_rates=discount_sensitivity,
        )
    )
    print("\nKey takeaways:")
    print(
        f"- Base case value: ~{fmt_share_value(float(results['fair_value_per_share']))}/share "
        f"at {growth_rate_percent:.1f}% growth and {discount_rate_percent:.1f}% discount."
    )
    print(
        f"- Terminal value contributes about {float(results['terminal_weight']) * 100:.0f}% "
        "of enterprise value."
    )
    if snapshot.current_price is not None and results["upside"] is not None:
        direction = "upside" if float(results["upside"]) >= 0 else "downside"
        print(
            f"- Versus the live price of ${snapshot.current_price:,.2f}, the model implies "
            f"{abs(float(results['upside'])) * 100:.1f}% {direction}."
        )


if __name__ == "__main__":
    main()
