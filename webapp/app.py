#!/usr/bin/env python3
"""Serves site/ at "/" and data/ at "/data".

Local dev:    python3 app.py
Production:   gunicorn app:app   (reads $PORT if set)

Run scraper/scrape.py first (or on a schedule) to (re)generate data/events.json —
this server only ever reads that static file, it never scrapes on request.
"""
import os
from pathlib import Path

from flask import Flask, send_from_directory

HERE = Path(__file__).parent
SITE_DIR = HERE / "site"
DATA_DIR = HERE / "data"

app = Flask(__name__, static_folder=None)


@app.route("/")
def index():
    return send_from_directory(SITE_DIR, "index.html")


@app.route("/<path:filename>")
def site_files(filename):
    return send_from_directory(SITE_DIR, filename)


@app.route("/data/<path:filename>")
def data_files(filename):
    return send_from_directory(DATA_DIR, filename)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    app.run(host="0.0.0.0", port=port, debug=True)
