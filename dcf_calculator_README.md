# DCF Calculator

This project now supports a ticker-first workflow:

- Enter only a stock code
- Auto-load live financial data
- Auto-fill default DCF assumptions
- Keep every assumption editable for analyst overrides
- Show fair value per share and a sensitivity table

## Files

- `dcf_core.py`: shared live-data fetch and DCF logic
- `dcf_calculator.py`: command-line calculator
- `dcf_server.py`: local web server for the browser tool
- `dcf_calculator.html`: browser UI

## Python CLI Example

```bash
python3 /workspace/dcf_calculator.py --ticker MSFT
```

Override any assumption:

```bash
python3 /workspace/dcf_calculator.py \
  --ticker MSFT \
  --growth-rate 12 \
  --discount-rate 10 \
  --exit-multiple 20
```

## Start The Web Version

```bash
python3 /workspace/dcf_server.py
```

Then open:

- `http://127.0.0.1:8000/dcf_calculator.html`

## Required Input

- `--ticker`

## Optional Analyst Overrides

- `--company`
- `--starting-fcf`
- `--growth-rate`
- `--discount-rate`
- `--years`
- `--exit-multiple`
- `--net-cash`
- `--shares-outstanding`
- `--growth-sensitivity`
- `--discount-sensitivity`

## Auto-Filled Values

The tool attempts to retrieve:

- latest annual free cash flow
- total cash
- total debt
- shares outstanding
- current price

It also estimates:

- growth rate from historical FCF trend
- discount rate from a simple beta-based approach
- exit multiple from current EV / FCF when available

## Notes

- The terminal value uses `terminal FCF × exit multiple`.
- Auto-filled assumptions are estimates, not investment advice.
- Analysts should review and adjust growth, WACC, and terminal multiple before relying on the output.
