import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from data_provider import DataProviderError, get_revenue_segments

load_dotenv()

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/revenue-segments")
def revenue_segments():
    ticker = request.args.get("ticker", "").strip().upper()
    period = request.args.get("period", "annual")

    if not ticker:
        return jsonify({"error": "ticker query parameter is required"}), 400

    try:
        data = get_revenue_segments(ticker, period=period)
    except DataProviderError as exc:
        return jsonify({"error": str(exc)}), 502

    return jsonify(data)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
