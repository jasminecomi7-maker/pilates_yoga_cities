"""Heuristic extraction of class/event listings from a page's visible text.

These sites have no shared structure (gym schedule tables, WordPress class
lists, masseria event blurbs, festival pages...), so instead of per-site CSS
selectors we scan the rendered text for lines that look like a recurring
class ("Martedì e Giovedì, ore 18:00") or a dated event ("23-26 luglio").
It is best-effort: tune STYLE_KEYWORDS / add a real parser in parsers.py for
a source if the generic pass produces noise.
"""
from __future__ import annotations

import re
import unicodedata

DAY_NAMES = {
    "lunedi": 0, "lun": 0,
    "martedi": 1, "mar": 1,
    "mercoledi": 2, "mer": 2,
    "giovedi": 3, "gio": 3,
    "venerdi": 4, "ven": 4,
    "sabato": 5, "sab": 5,
    "domenica": 6, "dom": 6,
}
DAY_DISPLAY = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"]

MONTHS = {
    "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "maggio": 5, "giugno": 6,
    "luglio": 7, "agosto": 8, "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12,
}

STYLE_KEYWORDS = [
    "hatha", "vinyasa", "ashtanga", "kundalini", "iyengar", "power yoga", "yin yoga",
    "yoga nidra", "nada yoga", "odaka yoga", "flying yoga", "reformer", "mat pilates",
    "pilates matwork", "cadillac", "chair", "pilates", "yoga",
]

_TIME_RE = re.compile(r"\b([01]?\d|2[0-3])[:.h][0-5]\d\b", re.I)
_ORE_RE = re.compile(r"\bore\s+(\d{1,2})(?:[.:](\d{2}))?\b", re.I)
_DAY_WORD_RE = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in sorted(DAY_NAMES, key=len, reverse=True)) + r")\b",
    re.I,
)
_OGNI_RE = re.compile(r"\bogni\b", re.I)
_DATE_TEXT_RE = re.compile(
    r"\b(\d{1,2})(?:\s*[-–]\s*(\d{1,2}))?\s+(" + "|".join(MONTHS.keys()) + r")(?:\s+(\d{4}))?\b",
    re.I,
)
_DATE_NUM_RE = re.compile(r"\b(\d{1,2})[/.](\d{1,2})(?:[/.](\d{2,4}))?\b")


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def lines_from_text(text: str) -> list[str]:
    lines = [l.strip() for l in text.splitlines()]
    lines = [re.sub(r"\s+", " ", l) for l in lines if l]
    deduped = []
    for l in lines:
        if not deduped or deduped[-1] != l:
            deduped.append(l)
    return deduped


def _find_days(line: str) -> list[int]:
    found = []
    for m in _DAY_WORD_RE.finditer(_strip_accents(line)):
        idx = DAY_NAMES[m.group(1).lower()]
        if idx not in found:
            found.append(idx)
    return found


def _find_times(line: str) -> list[str]:
    times = []
    for m in _TIME_RE.finditer(line):
        raw = m.group(0)
        sep = ":" if ":" in raw else ("." if "." in raw else "h")
        h, mi = raw.split(sep)
        times.append(f"{int(h):02d}:{mi}")
    for m in _ORE_RE.finditer(line):
        h = int(m.group(1))
        mi = m.group(2) or "00"
        val = f"{h:02d}:{mi}"
        if val not in times:
            times.append(val)
    return times


def _find_style(line: str) -> str | None:
    low = line.lower()
    for kw in STYLE_KEYWORDS:
        if kw in low:
            return kw.title()
    return None


def _valid_day_month(day: int, month: int) -> bool:
    return 1 <= month <= 12 and 1 <= day <= 31


def _find_dated_event(line: str, default_year: int):
    m = _DATE_TEXT_RE.search(_strip_accents(line).lower())
    if m:
        day1, day2, month_name, year_str = m.group(1), m.group(2), m.group(3), m.group(4)
        month = MONTHS.get(month_name)
        year = int(year_str) if year_str else default_year
        if month and _valid_day_month(int(day1), month) and (day2 is None or _valid_day_month(int(day2), month)):
            return {
                "date": f"{year:04d}-{month:02d}-{int(day1):02d}",
                "date_end": f"{year:04d}-{month:02d}-{int(day2):02d}" if day2 else None,
            }
    m = _DATE_NUM_RE.search(line)
    if m:
        d, mo, y = m.groups()
        year = int(y) if y else default_year
        if year < 100:
            year += 2000
        d, mo = int(d), int(mo)
        if not _valid_day_month(d, mo):
            return None
        return {"date": f"{year:04d}-{mo:02d}-{d:02d}", "date_end": None}
    return None


def extract_entries(text: str, default_year: int) -> list[dict]:
    """Scan visible page text and return candidate schedule/event entries."""
    lines = lines_from_text(text)
    entries = []
    for i, line in enumerate(lines):
        if len(line) > 220:
            continue
        days = _find_days(line)
        times = _find_times(line)
        ogni = bool(_OGNI_RE.search(line))
        is_recurring = (days or ogni) and times
        dated = None if is_recurring else _find_dated_event(line, default_year)

        if not is_recurring and not dated:
            continue

        title = None
        for back in range(1, 4):
            j = i - back
            if j < 0:
                break
            cand = lines[j]
            if len(cand) > 100 or _TIME_RE.search(cand) or _find_days(cand):
                continue
            if not any(ch.isalpha() for ch in cand):
                continue
            title = cand
            break
        if not title:
            title = re.sub(r"^(quando|giorni|orario|orari|ore)\s*[:\-]\s*", "", line, flags=re.I)[:80]

        entry = {
            "title": title,
            "style": _find_style(line) or _find_style(title),
            "raw_text": line,
        }
        if dated:
            entry["type"] = "event"
            entry["date"] = dated["date"]
            entry["date_end"] = dated["date_end"]
            entry["times"] = times or None
        else:
            entry["type"] = "recurring"
            entry["days"] = [DAY_DISPLAY[d] for d in days] if days else None
            entry["times"] = times or None

        entries.append(entry)

    # de-duplicate near-identical entries (same raw line seen via overlapping windows)
    seen = set()
    unique = []
    for e in entries:
        key = e["raw_text"]
        if key in seen:
            continue
        seen.add(key)
        unique.append(e)
    return unique
