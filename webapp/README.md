# Pilates & Yoga a Lecce

Aggregates pilates/yoga class schedules and events from Lecce-area gyms,
studios, associations, and special venues (masserie, beach clubs, parks)
into one browsable page.

## How it works

1. **`scraper/sources.json`** — editable list of venues to scrape (name, URL,
   category, discipline). Add a new venue by adding an entry here — no code
   change needed unless the site needs a custom parser.
2. **`scraper/scrape.py`** — fetches each source URL and runs a heuristic
   extractor (`scraper/extract.py`) that looks for recurring weekly classes
   ("Martedì e Giovedì, ore 18:00") and dated one-off events ("20-27
   giugno"). Writes the result to `data/events.json`.
3. **`site/`** — a static page that reads `data/events.json` and renders it,
   filterable by discipline, venue type, and day. It never scrapes live —
   it only ever reads the JSON file `scrape.py` produced.
4. **`app.py`** — tiny Flask server that serves `site/` and `data/` locally.

This is a **scheduled scrape → static data** model: run `scrape.py`
periodically (manually, via cron, or `launchd` on macOS) to refresh the
data; the web page itself stays fast and simple.

## Setup

```bash
cd webapp
python3 -m venv scraper/.venv
source scraper/.venv/bin/activate
pip install -r scraper/requirements.txt
```

## Usage

```bash
# 1. Scrape all sources -> data/events.json
python3 scraper/scrape.py

# 2. Serve the site
python3 app.py
# open http://127.0.0.1:5050
```

## Adding a new venue

Add an entry to `scraper/sources.json`:

```json
{
  "id": "some-unique-id",
  "name": "Venue Name",
  "url": "https://example.com/orari",
  "category": "studio",   // studio | association | gym | masseria | beach_club | park
  "discipline": "yoga",   // yoga | pilates | both
  "city": "Lecce",
  "parser": "generic",
  "enabled": true
}
```

Re-run `scrape.py`. If the generic heuristic produces noise or misses real
classes for a given site (common on pages with unusual layouts, PDF
timetables, or JS-rendered schedules), that source still gets its own tile
on the page (marked "Orari non disponibili") with a direct link, and is a
good candidate for a dedicated parser function later.

## Deploying (e.g. to Render, for QA)

The deployed service only *serves* `data/events.json` — it never scrapes on
request — so `webapp/requirements.txt` intentionally has just `flask` +
`gunicorn`, not the scraping dependencies.

1. Push this repo to GitHub (or GitLab/Bitbucket).
2. On [render.com](https://render.com), create a free account, then
   **New > Blueprint** and point it at the repo — it will pick up
   [`render.yaml`](../render.yaml) at the repo root automatically
   (root directory `webapp`, build `pip install -r requirements.txt`,
   start `gunicorn app:app`).
   - Alternatively, **New > Web Service** manually with those same three
     settings if you'd rather not use the Blueprint.
3. Deploy. Render gives you a URL like `https://pilates-yoga-lecce-qa.onrender.com`.
4. Whenever `data/events.json` changes (after re-running `scrape.py`),
   commit and push it — Render redeploys automatically on push.

Free-tier web services spin down after inactivity and take ~30–60s to wake
on the next request — fine for QA, not for a public launch.

## Known limitations

- The extractor works on visible page text, not structured data — it does
  reasonably well on plain-text schedules but can miss classes shown only
  in images, PDFs, or JavaScript-rendered widgets (e.g. embedded booking
  calendars).
- Some sites block non-browser requests (403); the scraper sends a
  browser-like User-Agent, but a few sites may still need manual entries.
- Dated events without an explicit year are assumed to be in the current
  year; past events are filtered out automatically on each run.
