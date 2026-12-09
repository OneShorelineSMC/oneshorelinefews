"""Keep lookups/spanish.csv, the Spanish phrase list for the public pages, up to date (staff, 2026-12-09).

The public pages show in Spanish with ?lang=es (lookups.js, "Spanish"): any English phrase on the page that has a row
in spanish.csv shows its Spanish instead, once the row is reviewed (checked_by filled in). This script adds the rows:

  - every line of lookups/display_text.csv (its {name} blanks kept, so one row covers every creek, time and number)
  - every other phrase the pages showed during a harvest (scripts/spanish_harvest.js writes them to a JSON file), with
    numbers, times and dates turned into blanks ({n}, {time}, {date}) and place names into {name}, so
    "Updated 3:05 p.m. PST" becomes "Updated {time} PST"
  - the National Weather Service alert names (NWS_EVENTS below), shown on the alert cards

It never changes a row's spanish, checked_by or checked_on, so the reviewer's work is kept. A phrase seen again gets
today's date in last_seen; a row not seen for a while (the English changed, or the page no longer shows it) can be
deleted. New rows come in with spanish blank; scripts/translate_spanish.py fills those with DeepL drafts.

priority: 1 = status words, what to do, warnings and the 911 line (review these first); 2 = shown often; 3 = the rest.

Usage: python scripts/spanish_phrases.py lookups/spanish.csv [--misses HARVEST.json] [--data DIR_WITH_creeks.json]
(HARVEST.json is what scripts/spanish_harvest.js writes; --data: a folder with the data branch files, for the place names)
"""

import csv
import datetime as dt
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIELDS = ["english", "spanish", "priority", "where", "note", "checked_by", "checked_on", "last_seen"]
# NWS alert names that can show on the alert cards (hero.js); NWS's own Spanish names are in spanish_glossary.csv
NWS_EVENTS = ["Flood Warning", "Flood Watch", "Flood Advisory", "Flood Statement", "Flash Flood Warning", "Flash Flood Watch",
              "Flash Flood Statement", "Coastal Flood Warning", "Coastal Flood Watch", "Coastal Flood Advisory",
              "Coastal Flood Statement", "High Surf Warning", "High Surf Advisory", "Beach Hazards Statement",
              "Hydrologic Outlook", "Special Weather Statement", "Wind Advisory", "High Wind Warning", "High Wind Watch",
              "Severe Thunderstorm Warning", "Tornado Warning", "Tsunami Warning", "Tsunami Advisory", "Tsunami Watch"]
# display_text.csv keys whose wording matters most (statuses, what to do, warnings, 911)
FIRST = re.compile(r"^(verdict_|status_|why_|e911|rain_(heavy|vheavy|severe|now)|trend_|eoc_action_|tide_.*(flood|likely|status)|smc_alert)")
NOT_TEXT = re.compile(r"^(url_|contact_phone$|contact_email$)")
WD = r"(?:lun|mar|mié|jue|vie|sáb|dom)"
MO = r"(?:ene|feb|mar|abr|may|jun|jul|ago|sept?|oct|nov|dic)"
MONTHS = r"(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)"
SPANISH_ONLY = re.compile(r"^(?:" + WD + "|" + MO + r"|de|a\.?\s?m\.?|p\.?\s?m\.?|hoy|mañana|[\s\d.,:·–\-/()])+$", re.I)
# words that turn up as labels in the data but aren't place names
GENERIC = {"Today", "Tonight", "Tomorrow", "Intense", "Heavy", "Damage", "Stage", "Stage_bkup", "Streamflow", "Rain", "Flow",
           "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun", "Map", "Normal"}
# the made-up storm alert the harvest uses (spanish_harvest.js): not page wording
HARVEST_ALERT = re.compile(r"issued .* by NWS|^\* (WHAT|WHERE|WHEN)|Turn around, don|excessive rainfall continues|^Until .* PST\.$|^San Mateo County\.$")


def place_names(data_dir):
    """Creek, gauge, station and city names (kept in English, so they become {name} in a phrase)."""
    names = set()

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("name", "short", "label", "site_name", "where", "place", "station", "area", "city") and isinstance(v, str):
                    names.add(v.strip())
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for f in glob.glob(os.path.join(data_dir, "*.json")) if data_dir else []:
        try:
            with open(f, encoding="utf-8") as fh:
                walk(json.load(fh))
        except (OSError, ValueError):
            pass
    for f in ("creek_facts.csv", "tide_stations.csv", "creeks.csv", "creek_gauges.csv"):
        p = os.path.join(ROOT, "lookups", f)
        if os.path.exists(p):
            with open(p, encoding="utf-8-sig", newline="") as fh:
                for r in csv.DictReader(fh):
                    for k in ("name", "city", "label", "short", "station_name", "site_name", "creek_name", "gauge_label"):
                        if r.get(k):
                            names.add(r[k].strip())
    return sorted((n for n in names if 2 < len(n) < 60 and not re.search(r"\d", n) and n[0].isupper() and n not in GENERIC
                   and not re.search(r"Flood|Watch|Warning|Monitoring|Advisory|Normal|Statement|Level", n)), key=len, reverse=True)


def blanks(t, names):
    """'Updated 3:05 p.m. PST' -> 'Updated {time} PST'; numbers {n}, dates {date}, place names {name}; repeats numbered."""
    s = t
    s = re.sub(r"\b(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo),?\s+(?=\d)", "", s)
    s = re.sub(r"\b\d{1,2}\s+de\s+" + MONTHS + r"(?:\s+de\s+\d{4})?", "{date}", s)
    s = re.sub(r"\b" + MONTHS + r"\s+de\s+\d{4}", "{date}", s)
    s = re.sub(r"\b\d{1,2}(?::\d\d)?\s?[ap](?=–)", "{time}", s)
    s = re.sub(r"\b\d{1,2}(?::\d\d)?\s?(?:a\.\s?m\.|p\.\s?m\.|AM|PM)(?=\W|$)", "{time}", s)
    s = re.sub(r"\b\d{1,2}\s+(?:de\s+)?" + MO + r"\b\.?(?:\s+(?:de\s+)?\d{4})?", "{date}", s)
    s = re.sub(r"\b" + WD + r"\b\.?,?\s+(?=\{(?:time|date)\})", "", s)
    s = re.sub(r"(?<![\w{])-?\d[\d,]*(?:\.\d+)?(?![\w}])", "{n}", s)
    for n in names:
        if n in s and n != s:
            s = s.replace(n, "{name}")
    count = {}

    def number(m):
        k = m.group(1)
        count[k] = count.get(k, 0) + 1
        return "{" + k + ("" if count[k] == 1 else str(count[k])) + "}"
    return re.sub(r"\{(n|time|date|name)\}", number, s)


def harvested(misses, names):
    """{english: {n, pages, where, example}} from a harvest file."""
    rows = {}
    for t, v in misses.items():
        t = t.strip()
        if t in names or SPANISH_ONLY.match(t) or HARVEST_ALERT.search(t):
            continue
        g = blanks(t, names)
        if not re.search(r"[A-Za-z]{2}", re.sub(r"\{\w+\}", "", g)):
            continue
        r = rows.setdefault(g, {"n": 0, "pages": set(), "where": v.get("where", ""), "example": t if t != g else ""})
        r["n"] += v.get("n", 1)
        r["pages"].update(v.get("pages") or [])
    return rows


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: (r.get(k) or "").strip() for k in FIELDS} for r in csv.DictReader(f)]


def write(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\r\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


def update(rows, display_text, misses=None, names=(), today=None, hits=()):
    today = today or dt.date.today().isoformat()
    by = {r["english"]: r for r in rows}
    order = [r["english"] for r in rows]

    def add(english, priority, where, note):
        english = re.sub(r"\s+", " ", english).strip()
        if not english:
            return
        r = by.get(english)
        if r is None:
            r = by[english] = {k: "" for k in FIELDS}
            r.update(english=english, priority=str(priority), where=where, note=note)
            order.append(english)
        else:
            if not r.get("note") and note:
                r["note"] = note
            if not r.get("where") and where:
                r["where"] = where
            if r.get("priority") and str(priority) < r["priority"]:
                r["priority"] = str(priority)
        r["last_seen"] = today
    for d in display_text:
        k, t = d.get("key", ""), (d.get("text") or "").strip()
        if not k or NOT_TEXT.match(k) or not re.search(r"[A-Za-z]{2}", t):
            continue
        add(t, 1 if FIRST.match(k) else 2, d.get("shown_on", ""), "display_text " + k)
    for e in NWS_EVENTS:
        add(e, 1, "alert cards (NWS alert name)", "NWS alert name: use the NWS Spanish name (spanish_glossary.csv)")
    if misses:
        for g, v in sorted(harvested(misses, list(names)).items(), key=lambda x: -x[1]["n"]):
            pages = ", ".join(sorted(p.replace(".html", "") for p in v["pages"]))
            add(g, 2 if v["n"] >= 50 else 3, pages + (" (" + v["where"] + ")" if v["where"] else ""),
                ("e.g. " + v["example"])[:200] if v["example"] else "")
    for e in hits or ():   # rows the pages matched during the harvest
        if e in by:
            by[e]["last_seen"] = today
    out = [by[e] for e in order]
    out.sort(key=lambda r: (r.get("priority") or "9"))   # stable: within a priority, the order they came in
    return out


def main(argv):
    path = argv[1]
    misses, hits = None, ()
    if "--misses" in argv:
        with open(argv[argv.index("--misses") + 1], encoding="utf-8") as f:
            misses = json.load(f)
        if "misses" in misses:   # spanish_harvest.js: {"misses": {...}, "hits": [...]}
            misses, hits = misses["misses"], misses.get("hits") or ()
    data_dir = argv[argv.index("--data") + 1] if "--data" in argv else None
    with open(os.path.join(ROOT, "lookups", "display_text.csv"), encoding="utf-8-sig", newline="") as f:
        display_text = list(csv.DictReader(f))
    rows = read(path)
    before = len(rows)
    rows = update(rows, display_text, misses, place_names(data_dir) if misses else (), hits=hits)
    write(path, rows)
    todo = sum(1 for r in rows if not r["spanish"])
    print(f"spanish.csv: {len(rows)} rows ({len(rows) - before} new); {todo} without Spanish; "
          f"{sum(1 for r in rows if r['spanish'] and not r['checked_by'])} drafts waiting for review")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
