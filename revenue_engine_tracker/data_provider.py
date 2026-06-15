import os

import requests

FMP_BASE_URL = "https://financialmodelingprep.com/stable"


class DataProviderError(Exception):
    pass


def get_revenue_segments(ticker, period="annual"):
    """Return revenue-by-segment data for a ticker as {ticker, labels, datasets}."""
    api_key = os.environ.get("FMP_API_KEY")
    if not api_key:
        demo = DEMO_DATA.get(ticker.upper())
        if demo is None:
            raise DataProviderError(
                "No FMP_API_KEY configured, and no demo data is available for "
                f"'{ticker}'. Set FMP_API_KEY in your .env file to look up any "
                "company (demo data is only bundled for AAPL)."
            )
        return demo

    resp = requests.get(
        f"{FMP_BASE_URL}/revenue-product-segmentation",
        params={"symbol": ticker, "period": period, "structure": "flat", "apikey": api_key},
        timeout=10,
    )
    if resp.status_code != 200:
        raise DataProviderError(f"FMP API request failed with status {resp.status_code}")

    raw = resp.json()
    if not raw:
        raise DataProviderError(f"No revenue segment data found for '{ticker}'")

    return _transform(raw, ticker)


def _transform(raw, ticker):
    raw_sorted = sorted(raw, key=lambda item: item["date"])
    labels = [item["date"] for item in raw_sorted]

    segment_names = set()
    for item in raw_sorted:
        segment_names.update(item["data"].keys())

    datasets = [
        {
            "label": name,
            "data": [item["data"].get(name) for item in raw_sorted],
        }
        for name in sorted(segment_names)
    ]

    return {"ticker": ticker.upper(), "labels": labels, "datasets": datasets}


# Bundled so the app shows something real even without an API key.
_AAPL_RAW = [
    {"date": "2019-09-28", "data": {"Mac": 25740000000, "Service": 46291000000, "Wearables, Home and Accessories": 24482000000, "iPad": 21280000000, "iPhone": 142381000000}},
    {"date": "2020-09-26", "data": {"Mac": 28622000000, "Service": 53768000000, "Wearables, Home and Accessories": 30620000000, "iPad": 23724000000, "iPhone": 137781000000}},
    {"date": "2021-09-25", "data": {"Mac": 35190000000, "Service": 68425000000, "Wearables, Home and Accessories": 38367000000, "iPad": 31862000000, "iPhone": 191973000000}},
    {"date": "2022-09-24", "data": {"Mac": 40177000000, "Service": 78129000000, "Wearables, Home and Accessories": 41241000000, "iPad": 29292000000, "iPhone": 205489000000}},
    {"date": "2023-09-30", "data": {"Mac": 29357000000, "Service": 85200000000, "Wearables, Home and Accessories": 39845000000, "iPad": 28300000000, "iPhone": 200583000000}},
    {"date": "2024-09-28", "data": {"Mac": 29984000000, "Service": 96169000000, "Wearables, Home and Accessories": 37005000000, "iPad": 26694000000, "iPhone": 201183000000}},
    {"date": "2025-09-27", "data": {"Mac": 33708000000, "Service": 109158000000, "Wearables, Home and Accessories": 35686000000, "iPad": 28023000000, "iPhone": 209586000000}},
]

DEMO_DATA = {"AAPL": _transform(_AAPL_RAW, "AAPL")}
