#!/usr/bin/env python3
"""Scrape all sources in sources.json and write ../data/events.json.

Run manually or on a schedule (cron/launchd) — this is the "update" step;
the web page only ever reads the resulting static JSON file, it does not
scrape live.

    python3 scrape.py
"""
import datetime
import json
import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from extract import extract_entries

HERE = Path(__file__).parent
SOURCES_PATH = HERE / "sources.json"
OUTPUT_PATH = HERE.parent / "data" / "events.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "it-IT,it;q=0.9,en;q=0.5",
}
TIMEOUT = 15
NOISE_TAGS = ["script", "style", "nav", "footer", "header", "noscript", "svg", "form"]


def fetch_text(url: str) -> str:
    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")
    for tag in soup.find_all(NOISE_TAGS):
        tag.decompose()
    return soup.get_text(separator="\n")


def _is_future_or_recurring(entry: dict, today: datetime.date) -> bool:
    if entry["type"] != "event":
        return True
    end = entry.get("date_end") or entry["date"]
    return datetime.date.fromisoformat(end) >= today


def scrape_source(source: dict, default_year: int) -> dict:
    result = {
        "source_id": source["id"],
        "source_name": source["name"],
        "source_url": source["url"],
        "category": source["category"],
        "discipline": source["discipline"],
        "city": source["city"],
        "scraped_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status": "ok",
        "error": None,
        "entries": [],
    }
    try:
        text = fetch_text(source["url"])
        entries = extract_entries(text, default_year)
        result["entries"] = [e for e in entries if _is_future_or_recurring(e, datetime.date.today())]
        if not result["entries"]:
            result["status"] = "no_matches"
    except Exception as exc:  # noqa: BLE001 - one bad source shouldn't kill the run
        result["status"] = "error"
        result["error"] = str(exc)
    return result


def main():
    sources = json.loads(SOURCES_PATH.read_text())["sources"]
    today = datetime.date.today()
    results = []
    for source in sources:
        if not source.get("enabled", True):
            continue
        print(f"Scraping {source['name']} ({source['url']}) ...", file=sys.stderr)
        result = scrape_source(source, today.year)
        status = result["status"]
        n = len(result["entries"])
        print(f"  -> {status}, {n} entr{'y' if n == 1 else 'ies'}", file=sys.stderr)
        results.append(result)

    output = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sources": results,
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2))
    print(f"Wrote {OUTPUT_PATH}", file=sys.stderr)


if __name__ == "__main__":
    main()
