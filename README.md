# DCF Calculator

Discounted Cash Flow (DCF) valuation tool with live ticker data, web UI, and CLI.

## Features

- **Ticker-first workflow** — enter a stock code, auto-load live financial data
- **Auto-filled assumptions** — growth rate, discount rate, exit multiple estimated from data
- **Fully editable** — override any assumption for your own analysis
- **Fair value per share** + sensitivity table
- **Two interfaces** — CLI and browser-based web UI

## Quick Start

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

### Web UI

```bash
python3 dcf_server.py
```

Then open `http://127.0.0.1:8000/dcf_calculator.html` in your browser.

## Files

| File | Description |
|------|-------------|
| `dcf_core.py` | Shared live-data fetch and DCF logic |
| `dcf_calculator.py` | Command-line calculator |
| `dcf_server.py` | Local web server for the browser UI |
| `dcf_calculator.html` | Browser-based UI |

## Required Input

- `--ticker` — stock ticker symbol

## Optional Overrides

- `--company` — company name
- `--starting-fcf` — starting free cash flow
- `--growth-rate` — annual FCF growth rate (%)
- `--discount-rate` — discount rate / WACC (%)
- `--years` — projection period (years)
- `--exit-multiple` — terminal EV/FCF multiple
- `--net-cash` — net cash (cash minus debt)
- `--shares-outstanding` — shares outstanding
- `--growth-sensitivity` — growth rate sensitivity range
- `--discount-sensitivity` — discount rate sensitivity range

## Disclaimer

Auto-filled assumptions are estimates, not investment advice. Always review and adjust growth, WACC, and terminal multiple before relying on the output.
