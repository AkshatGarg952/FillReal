# FillReal

FillReal is a small, independent, read only Python tool for recording public Hyperliquid L2 books and replaying marketable order fills. It has no wallet support, credentials, order placement, f.xyz integration, price prediction, funding or passive queue model. Results are estimates based on the snapshots captured.

## Install

```sh
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[test]"
```

## Capture public books

```sh
fillreal record --coin ETH --file eth.jsonl --duration-seconds 300
```

Capture appends JSONL snapshots with raw payload, normalized sorted levels, exchange and local receive times, session IDs and sequence numbers. Reconnect starts a new session, so replay does not bridge disconnections. Only public market data is requested.

## Replay

```sh
fillreal replay --file fixtures/eth.jsonl --side buy --qty 1 --decision-ms 10000 --delay-ms 0,250,500 --fee-bps 4 --max-age-ms 1000 --depth-factors 1,0.5 --output report.json
```

CSV is supported with `--output report.csv`. Decision reference is the best ask for a buy and best bid for a sell at decision time. Execution uses the latest valid captured book at or before decision plus delay; no interpolation or future peek is used. Stale or missing scenarios are explicitly unevaluable. Fees apply to filled notional only. A depth factor scales each observed level independently.

## Streamlit UI

```sh
streamlit run fillreal/ui.py
```

Upload a captured JSONL recording or use the included synthetic fixture, set side, quantity, decision time, delay, fee, freshness and depth assumptions, then inspect and download JSON or CSV reports.

The report includes assumptions, timestamps, age, requested/filled/unfilled quantities, VWAP, signed slippage, fee, reason codes, simulator version and SHA-256 recording hash (in JSON metadata). Sample fixture is synthetic and not representative of actual liquidity.

## Tests

```sh
python -m pytest
```
