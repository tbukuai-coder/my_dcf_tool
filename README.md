# DCF Calculator

Discounted Cash Flow (DCF) valuation tool with live ticker data, interactive web UI, and CLI.

## Features

- **Ticker-first workflow** — enter a stock code, auto-load live financial data
- **Auto-filled assumptions** — growth rate, discount rate, exit multiple estimated from data
- **Fully editable** — override any assumption for your own analysis
- **Fair value per share** + sensitivity table + valuation bridge chart
- **Two interfaces** — CLI and Streamlit web UI

## Quick Start

### Streamlit Web UI

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open `http://localhost:8501` in your browser.

### CLI

```bash
python3 dcf_calculator.py --ticker MSFT
```

Override assumptions:

```bash
python3 dcf_calculator.py \
  --ticker MSFT \
  --growth-rate 12 \
  --discount-rate 10 \
  --exit-multiple 20
```

## Files

| File | Description |
|------|-------------|
| `dcf_core.py` | Shared live-data fetch and DCF logic |
| `dcf_calculator.py` | Command-line calculator |
| `app.py` | **Streamlit web UI** |
| `requirements.txt` | Python dependencies |
| `.streamlit/config.toml` | Streamlit theme config |
| `dcf_server.py` | Legacy web server (kept for reference) |
| `dcf_calculator.html` | Legacy browser UI (kept for reference) |

## Deploy to Streamlit Cloud

The easiest way to run this tool for free:

1. Push to GitHub (already done!)
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repo → select `app.py` → Deploy

Free tier gives you a public URL with auto-deploy on git push.

## Required Input

- `--ticker` / Ticker field — stock ticker symbol

## Optional Overrides

- Starting FCF, growth rate, discount rate, years, exit multiple, net cash, shares outstanding
- Sensitivity table ranges (growth and discount rates)

## Disclaimer

Auto-filled assumptions are estimates, not investment advice. Always review and adjust growth, WACC, and terminal multiple before relying on the output.
