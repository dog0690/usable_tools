# Revenue Engine Tracker

A small Flask app that visualizes a public company's revenue by segment (its
"revenue engines") over time as a line chart — e.g. Apple's iPhone vs.
Services vs. Mac revenue, year over year.

## How it works

- Enter a stock ticker (e.g. `AAPL`, `MSFT`, `AMZN`).
- The app fetches revenue-by-segment data from the
  [Financial Modeling Prep](https://site.financialmodelingprep.com/) API and
  plots each segment as a line over time.
- Without an API key, the app falls back to bundled demo data for Apple
  (`AAPL`) so it works out of the box.

## Setup

```bash
cd revenue_engine_tracker
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000.

## Enabling live lookups for any company

1. Get a free API key from https://site.financialmodelingprep.com/
2. Copy `.env.example` to `.env` and set `FMP_API_KEY=your_key_here`
3. Restart the app

## Notes

- Revenue segmentation depends on what each company reports in its 10-K/10-Q
  filings, so segment names and availability vary by company and may not be
  available for smaller companies.
- Without `FMP_API_KEY` set, only `AAPL` works (using bundled demo data).
