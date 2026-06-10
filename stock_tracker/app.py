import os
import sqlite3
import time

import yfinance as yf
from flask import Flask, render_template, request, redirect, url_for, flash, g

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "portfolio.db")

PRICE_CACHE_TTL = 60          # seconds
NAME_CACHE_TTL = 60 * 60 * 24  # 24 hours

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-key-stock-tracker")

SCHEMA = """
CREATE TABLE IF NOT EXISTS holdings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    shares REAL NOT NULL,
    cost_basis REAL NOT NULL,
    purchase_date TEXT,
    notes TEXT
);
"""

_price_cache = {}
_name_cache = {}


def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_db(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(SCHEMA)
    conn.commit()
    conn.close()


def get_quote(ticker):
    """Return current price info for a ticker, cached for PRICE_CACHE_TTL seconds."""
    ticker = ticker.upper()
    now = time.time()
    cached = _price_cache.get(ticker)
    if cached and now - cached["time"] < PRICE_CACHE_TTL:
        return cached["data"]

    data = {"price": None, "previous_close": None, "currency": None, "error": None}
    try:
        fast_info = yf.Ticker(ticker).fast_info
        price = fast_info.get("lastPrice")
        if price is None:
            raise ValueError("No price data found")
        data["price"] = price
        data["previous_close"] = fast_info.get("previousClose")
        data["currency"] = fast_info.get("currency", "USD")
    except Exception as exc:
        data["error"] = str(exc)

    _price_cache[ticker] = {"time": now, "data": data}
    return data


def get_company_name(ticker):
    """Return a human-readable company name for a ticker, cached for a day."""
    ticker = ticker.upper()
    now = time.time()
    cached = _name_cache.get(ticker)
    if cached and now - cached["time"] < NAME_CACHE_TTL:
        return cached["data"]

    name = ticker
    try:
        info = yf.Ticker(ticker).get_info()
        name = info.get("shortName") or info.get("longName") or ticker
    except Exception:
        pass

    _name_cache[ticker] = {"time": now, "data": name}
    return name


def clear_price_cache():
    _price_cache.clear()


def parse_holding_form(form):
    """Validate and normalize the add/edit holding form. Returns (data, error)."""
    ticker = form.get("ticker", "").strip().upper()
    shares_raw = form.get("shares", "").strip()
    cost_basis_raw = form.get("cost_basis", "").strip()
    purchase_date = form.get("purchase_date", "").strip() or None
    notes = form.get("notes", "").strip() or None

    if not ticker:
        return None, "Ticker symbol is required."

    try:
        shares = float(shares_raw)
        if shares <= 0:
            raise ValueError
    except ValueError:
        return None, "Shares must be a positive number."

    try:
        cost_basis = float(cost_basis_raw)
        if cost_basis < 0:
            raise ValueError
    except ValueError:
        return None, "Average cost must be a non-negative number."

    quote = get_quote(ticker)
    if quote["error"] or quote["price"] is None:
        return None, f'Could not find ticker "{ticker}". Please check the symbol.'

    return {
        "ticker": ticker,
        "shares": shares,
        "cost_basis": cost_basis,
        "purchase_date": purchase_date,
        "notes": notes,
    }, None


@app.route("/")
def index():
    db = get_db()
    holdings = db.execute("SELECT * FROM holdings ORDER BY ticker").fetchall()

    rows = []
    total_cost = 0.0
    total_value = 0.0
    total_day_change = 0.0

    for holding in holdings:
        quote = get_quote(holding["ticker"])
        cost = holding["shares"] * holding["cost_basis"]
        total_cost += cost

        row = {
            "id": holding["id"],
            "ticker": holding["ticker"],
            "name": get_company_name(holding["ticker"]),
            "shares": holding["shares"],
            "cost_basis": holding["cost_basis"],
            "purchase_date": holding["purchase_date"],
            "notes": holding["notes"],
            "price": quote["price"],
            "value": None,
            "gain": None,
            "gain_pct": None,
            "day_change_pct": None,
        }

        if quote["price"] is not None:
            value = holding["shares"] * quote["price"]
            gain = value - cost
            row["value"] = value
            row["gain"] = gain
            row["gain_pct"] = (gain / cost * 100) if cost else 0
            total_value += value

            prev_close = quote["previous_close"]
            if prev_close:
                day_change_pct = (quote["price"] - prev_close) / prev_close * 100
                day_change_value = (quote["price"] - prev_close) * holding["shares"]
                row["day_change_pct"] = day_change_pct
                total_day_change += day_change_value

        rows.append(row)

    total_gain = total_value - total_cost
    summary = {
        "total_cost": total_cost,
        "total_value": total_value,
        "total_gain": total_gain,
        "total_gain_pct": (total_gain / total_cost * 100) if total_cost else 0,
        "total_day_change": total_day_change,
    }

    return render_template("index.html", rows=rows, summary=summary)


@app.route("/add", methods=["GET", "POST"])
def add_holding():
    if request.method == "POST":
        data, error = parse_holding_form(request.form)
        if error:
            flash(error, "danger")
            return render_template("add_edit.html", holding=request.form, action="Add")

        db = get_db()
        db.execute(
            "INSERT INTO holdings (ticker, shares, cost_basis, purchase_date, notes) "
            "VALUES (:ticker, :shares, :cost_basis, :purchase_date, :notes)",
            data,
        )
        db.commit()
        flash(f"Added {data['ticker']} to your portfolio.", "success")
        return redirect(url_for("index"))

    return render_template("add_edit.html", holding=None, action="Add")


@app.route("/edit/<int:holding_id>", methods=["GET", "POST"])
def edit_holding(holding_id):
    db = get_db()
    holding = db.execute("SELECT * FROM holdings WHERE id = ?", (holding_id,)).fetchone()
    if holding is None:
        flash("Holding not found.", "danger")
        return redirect(url_for("index"))

    if request.method == "POST":
        data, error = parse_holding_form(request.form)
        if error:
            flash(error, "danger")
            return render_template(
                "add_edit.html", holding=request.form, action="Edit", holding_id=holding_id
            )

        db.execute(
            "UPDATE holdings SET ticker = :ticker, shares = :shares, cost_basis = :cost_basis, "
            "purchase_date = :purchase_date, notes = :notes WHERE id = :id",
            {**data, "id": holding_id},
        )
        db.commit()
        flash(f"Updated {data['ticker']}.", "success")
        return redirect(url_for("index"))

    return render_template("add_edit.html", holding=holding, action="Edit", holding_id=holding_id)


@app.route("/delete/<int:holding_id>", methods=["POST"])
def delete_holding(holding_id):
    db = get_db()
    holding = db.execute("SELECT ticker FROM holdings WHERE id = ?", (holding_id,)).fetchone()
    db.execute("DELETE FROM holdings WHERE id = ?", (holding_id,))
    db.commit()
    if holding:
        flash(f"Removed {holding['ticker']} from your portfolio.", "info")
    return redirect(url_for("index"))


@app.route("/refresh")
def refresh_prices():
    clear_price_cache()
    flash("Prices refreshed.", "info")
    return redirect(url_for("index"))


init_db()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
