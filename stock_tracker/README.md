# Stock Tracker

A small Flask web app for tracking a personal stock portfolio. Add your
holdings (ticker, shares, average cost) and the app fetches live prices via
[yfinance](https://github.com/ranaroussi/yfinance) to show current value,
gain/loss, and the day's change.

## Features

- Add, edit, and remove stock holdings
- Live price lookups (cached for 60 seconds)
- Portfolio summary: total value, total cost, total gain/loss, today's change
- Per-holding gain/loss ($ and %) and daily change %

## Setup

```bash
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000 in your browser.

## Docker

```bash
docker build -t stock-tracker .
docker run -p 5000:5000 stock-tracker
```

## Data

Holdings are stored locally in `portfolio.db` (SQLite), created
automatically on first run.
