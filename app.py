"""
DCF Calculator — Streamlit App
Discounted Cash Flow valuation with live ticker data.
"""

import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go

from dcf_core import (
    CompanySnapshot,
    build_sensitivity_table,
    dcf_value,
    extract_fcf_series,
    fetch_company_snapshot,
    infer_discount_rate,
    infer_exit_multiple,
    infer_growth_rate,
    to_billions,
)

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="DCF Calculator",
    page_icon="📊",
    layout="wide",
)

st.title("📊 DCF Calculator")
st.caption("Discounted Cash Flow valuation with live ticker data from Yahoo Finance")

# ── Sidebar: inputs ──────────────────────────────────────────────────────────
st.sidebar.header("⚙️ Assumptions")

ticker_input = st.sidebar.text_input(
    "Stock Ticker",
    value="MSFT",
    help="e.g. MSFT, AAPL, GOOGL, 3034.HK",
).strip().upper()

# Fetch live data
snapshot = None
fetch_error = None
if ticker_input:
    try:
        with st.sidebar.status(f"Fetching data for {ticker_input}...", expanded=True) as status:
            snapshot = fetch_company_snapshot(ticker_input)
            status.update(label=f"✅ Loaded {snapshot.ticker} — {snapshot.company}", state="complete")
    except Exception as e:
        fetch_error = str(e)
        st.sidebar.error(f"⚠️ {fetch_error}")

# Analyst overrides
st.sidebar.markdown("---")
st.sidebar.subheader("Analyst Overrides")

if snapshot:
    col1, col2 = st.sidebar.columns(2)
    with col1:
        starting_fcf = st.number_input(
            "Starting FCF ($B)",
            value=snapshot.starting_fcf,
            min_value=0.01,
            step=0.1,
            format="%.2f",
        )
        growth_rate = st.number_input(
            "FCF Growth Rate (%)",
            value=snapshot.growth_rate,
            min_value=0.1,
            max_value=50.0,
            step=0.5,
            format="%.1f",
        )
        discount_rate = st.number_input(
            "Discount Rate / WACC (%)",
            value=snapshot.discount_rate,
            min_value=1.0,
            max_value=30.0,
            step=0.5,
            format="%.1f",
        )
        years = st.number_input(
            "Forecast Years",
            value=snapshot.years,
            min_value=1,
            max_value=20,
            step=1,
        )
    with col2:
        exit_multiple = st.number_input(
            "Exit Multiple (x)",
            value=snapshot.exit_multiple,
            min_value=1.0,
            max_value=50.0,
            step=0.5,
            format="%.1f",
        )
        net_cash = st.number_input(
            "Net Cash ($B)",
            value=snapshot.net_cash,
            step=0.1,
            format="%.2f",
        )
        shares_outstanding = st.number_input(
            "Shares Outstanding (B)",
            value=snapshot.shares_outstanding,
            min_value=0.01,
            step=0.01,
            format="%.2f",
        )

    # Sensitivity ranges
    st.sidebar.markdown("---")
    st.sidebar.subheader("Sensitivity Ranges")
    growth_range = st.sidebar.text_input(
        "Growth rates (%, comma-separated)",
        value="8, 10, 12, 14, 16",
    )
    discount_range = st.sidebar.text_input(
        "Discount rates (%, comma-separated)",
        value="8, 9, 10, 11, 12",
    )

    growth_rates = [float(x.strip()) / 100 for x in growth_range.split(",") if x.strip()]
    discount_rates = [float(x.strip()) / 100 for x in discount_range.split(",") if x.strip()]
else:
    # Default values before ticker loaded
    col1, col2 = st.sidebar.columns(2)
    with col1:
        starting_fcf = st.number_input("Starting FCF ($B)", value=10.0, min_value=0.01, step=0.1)
        growth_rate = st.number_input("FCF Growth Rate (%)", value=10.0, min_value=0.1, step=0.5)
        discount_rate = st.number_input("Discount Rate / WACC (%)", value=10.0, min_value=1.0, step=0.5)
        years = st.number_input("Forecast Years", value=10, min_value=1, max_value=20, step=1)
    with col2:
        exit_multiple = st.number_input("Exit Multiple (x)", value=20.0, min_value=1.0, step=0.5)
        net_cash = st.number_input("Net Cash ($B)", value=0.0, step=0.1)
        shares_outstanding = st.number_input("Shares Outstanding (B)", value=1.0, min_value=0.01, step=0.01)

    growth_rates = [0.08, 0.10, 0.12, 0.14, 0.16]
    discount_rates = [0.08, 0.09, 0.10, 0.11, 0.12]

# ── Main panel ───────────────────────────────────────────────────────────────
if snapshot:
    # Run DCF
    results = dcf_value(
        starting_fcf=starting_fcf,
        growth_rate=growth_rate / 100,
        discount_rate=discount_rate / 100,
        years=int(years),
        exit_multiple=exit_multiple,
        net_cash=net_cash,
        shares_outstanding=shares_outstanding,
        current_price=snapshot.current_price,
    )

    fair_value = results["fair_value_per_share"]
    upside = results["upside"]

    # Header metrics
    st.markdown(f"## {snapshot.ticker} — {snapshot.company}")
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Fair Value / Share", f"${fair_value:,.0f}")
    if snapshot.current_price:
        delta_str = f"{upside * 100:+.1f}%" if upside else "N/A"
        m2.metric("Current Price", f"${snapshot.current_price:,.2f}", delta=delta_str)
    else:
        m2.metric("Current Price", "N/A")
    m3.metric("Enterprise Value", f"${results['enterprise_value']:,.1f}B")
    m4.metric("Equity Value", f"${results['equity_value']:,.1f}B")
    m5.metric("Terminal Weight", f"{results['terminal_weight'] * 100:.0f}%")

    # Valuation bridge chart
    st.markdown("---")
    st.subheader("Valuation Bridge")

    pv_fcf = float(results["pv_fcf_total"])
    pv_terminal = float(results["pv_terminal_value"])
    ev = float(results["enterprise_value"])

    fig = go.Figure()
    fig.add_trace(go.Waterfall(
        orientation="v",
        measure=["relative", "relative", "total", "relative", "total"],
        x=["PV of FCF", "PV of Terminal", "Enterprise Value", "Net Cash", "Equity Value"],
        y=[pv_fcf, pv_terminal, 0, net_cash, 0],
        text=[f"${pv_fcf:,.1f}B", f"${pv_terminal:,.1f}B", f"${ev:,.1f}B", f"${net_cash:,.1f}B", f"${results['equity_value']:,.1f}B"],
        textposition="outside",
        connector={"line": {"color": "rgb(63, 63, 63)"}},
        decreasing={"marker": {"color": "#ef553b"}},
        increasing={"marker": {"color": "#00cc96"}},
        totals={"marker": {"color": "#636efa"}},
    ))
    fig.update_layout(height=400, margin=dict(t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    # Sensitivity table
    st.markdown("---")
    st.subheader("Sensitivity Table — Fair Value / Share")

    table_data = build_sensitivity_table(
        starting_fcf=starting_fcf,
        years=int(years),
        exit_multiple=exit_multiple,
        net_cash=net_cash,
        shares_outstanding=shares_outstanding,
        growth_rates=growth_rates,
        discount_rates=discount_rates,
    )

    growth_labels = [f"{round(g * 100)}%" for g in growth_rates]
    discount_labels = [f"{round(d * 100)}%" for d in discount_rates]

    df_sensitivity = pd.DataFrame(
        [[f"${v:,.0f}" for v in row] for row in table_data],
        index=pd.Index(growth_labels, name="Growth ↓ / Discount →"),
        columns=discount_labels,
    )
    st.dataframe(df_sensitivity, use_container_width=True)

    # FCF projection chart
    st.markdown("---")
    st.subheader("FCF Projection")

    projected = [float(v) for v in results["projected_fcfs"]]
    discounted = [float(v) for v in results["pv_fcfs"]]
    years_list = list(range(1, int(years) + 1))

    fig2 = go.Figure()
    fig2.add_trace(go.Bar(x=years_list, y=projected, name="Projected FCF", marker_color="#636efa"))
    fig2.add_trace(go.Bar(x=years_list, y=discounted, name="PV of FCF", marker_color="#00cc96"))
    fig2.update_layout(
        barmode="group",
        xaxis_title="Year",
        yaxis_title="Billions ($)",
        height=400,
        margin=dict(t=20, b=20),
    )
    st.plotly_chart(fig2, use_container_width=True)

    # Assumptions & data sources
    st.markdown("---")
    with st.expander("📋 Data Sources & Notes", expanded=False):
        st.markdown(f"**Ticker:** {snapshot.ticker}")
        if snapshot.current_price:
            st.markdown(f"**Current Price:** ${snapshot.current_price:,.2f}")
        for note in snapshot.source_notes:
            st.markdown(f"- {note}")

    # Disclaimer
    st.markdown("---")
    st.caption("⚠️ Auto-filled assumptions are estimates, not investment advice. Always review and adjust growth, WACC, and terminal multiple before relying on the output.")
else:
    st.info("👈 Enter a stock ticker in the sidebar to get started.")
