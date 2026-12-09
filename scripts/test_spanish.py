"""Tests for the Spanish phrase list (spanish_phrases.py) and the DeepL drafts (translate_spanish.py). No network."""

import io
import json
import os
import sys
import tempfile
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spanish_phrases as sp  # noqa: E402
import translate_spanish as ts  # noqa: E402

fails = 0


def check(name, cond, got=None):
    global fails
    if not cond:
        fails += 1
        print("FAIL", name, "" if got is None else repr(got))


NAMES = ["San Bruno Creek", "Colma Creek", "Redwood City", "San Mateo"]

# blanks: numbers, times, dates and place names
check("time", sp.blanks("Updated 3:05 p.m. PST", NAMES) == "Updated {time} PST", sp.blanks("Updated 3:05 p.m. PST", NAMES))
check("numbers numbered", sp.blanks("3.4 ft above average high tide (10.4 ft NAVD88)", NAMES) == "{n} ft above average high tide ({n2} ft NAVD88)",
      sp.blanks("3.4 ft above average high tide (10.4 ft NAVD88)", NAMES))
check("NAVD88 kept", "NAVD88" in sp.blanks("10 ft NAVD88", NAMES))
check("names", sp.blanks("Colma Creek: No alerts. View details for Colma Creek", NAMES) == "{name}: No alerts. View details for {name2}",
      sp.blanks("Colma Creek: No alerts. View details for Colma Creek", NAMES))
check("spanish date", sp.blanks("miércoles, 9 de diciembre, today.", NAMES) == "{date}, today.", sp.blanks("miércoles, 9 de diciembre, today.", NAMES))
check("weekday + time", sp.blanks("until jue 9:01 p.m. · +1 more", NAMES) == "until {time} · +{n} more", sp.blanks("until jue 9:01 p.m. · +1 more", NAMES))
check("short date", sp.blanks("High tide 9 dic, 10:26 a.m.", NAMES) == "High tide {date}, {time}", sp.blanks("High tide 9 dic, 10:26 a.m.", NAMES))
check("english 'may' kept", sp.blanks("Water may reach the road", NAMES) == "Water may reach the road")
check("compact time", sp.blanks("Today, 5 p–8:15 p.m.", NAMES) == "Today, {time}–{time2}", sp.blanks("Today, 5 p–8:15 p.m.", NAMES))

# harvested: names alone, Spanish-only text and the test alert are left out; repeats merge
h = sp.harvested({"Colma Creek": {"n": 3}, "mié": {"n": 9}, "12 min ago": {"n": 2, "pages": ["Creeks.html"]},
                  "31 min ago": {"n": 5, "pages": ["SiteMap.html"]}, "Flooding caused by excessive rainfall continues.": {"n": 1}}, NAMES)
check("harvest merge", list(h) == ["{n} min ago"] and h["{n} min ago"]["n"] == 7 and h["{n} min ago"]["pages"] == {"Creeks.html", "SiteMap.html"}, h)

# update: keeps the reviewer's work, adds new rows blank, priorities
old = [{"english": "Be ready", "spanish": "Esté preparado", "priority": "1", "where": "", "note": "display_text verdict_ready",
        "checked_by": "MG", "checked_on": "2026-12-10", "last_seen": "2026-12-01"},
       {"english": "Old phrase", "spanish": "Frase vieja", "priority": "3", "where": "", "note": "", "checked_by": "", "checked_on": "", "last_seen": "2026-11-01"}]
dt_rows = [{"key": "verdict_ready", "text": "Be ready", "shown_on": "creek cards"}, {"key": "url_sandbags", "text": "https://x"},
           {"key": "summary_asof", "text": "Creek readings as of {time}", "shown_on": "home"}]
out = sp.update([dict(r) for r in old], dt_rows, {"5 min ago": {"n": 60, "pages": ["Creeks.html"], "where": "#rows"}}, NAMES, today="2026-12-09",
                hits=["Old phrase"])
by = {r["english"]: r for r in out}
check("kept translation", by["Be ready"]["spanish"] == "Esté preparado" and by["Be ready"]["checked_by"] == "MG")
check("seen today", by["Be ready"]["last_seen"] == "2026-12-09" and by["Old phrase"]["last_seen"] == "2026-12-09")
check("url skipped", "https://x" not in by)
check("new pattern row", by["Creek readings as of {time}"]["spanish"] == "" and by["Creek readings as of {time}"]["note"] == "display_text summary_asof")
check("harvested row", by["{n} min ago"]["priority"] == "2" and "Creeks" in by["{n} min ago"]["where"])
check("nws names", by["Flood Watch"]["priority"] == "1")
check("priority order", [r["priority"] for r in out] == sorted(r["priority"] for r in out))

# csv round trip with accents
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "s.csv")
    sp.write(p, out)
    back = sp.read(p)
    check("round trip", back[0]["english"] == out[0]["english"] and any(r["spanish"] == "Esté preparado" for r in back))
    with open(p, "rb") as f:
        raw = f.read()
    check("crlf + bom", raw.startswith(b"\xef\xbb\xbf") and b"\r\n" in raw)

# DeepL: blanks protected, glossary sent, rows with Spanish left alone, check notes
check("protect", ts.protect("{creek} is <rising> & {n} ft") == "<x>{creek}</x> is &lt;rising&gt; &amp; <x>{n}</x> ft")
check("unprotect", ts.unprotect("<x>{creek}</x> sube &amp; <x> {n} </x> pies") == "{creek} sube & {n} pies")
check("free api", ts.api_base("abc:fx").startswith("https://api-free.deepl.com"))
GL = [("Flood Watch", "Vigilancia de inundación"), ("Be ready", "Esté preparado")]
check("check term", ts.checks("Flood Watch until {time}", "Alerta de inundación hasta {time}", GL) == ['"Flood Watch" should be "Vigilancia de inundación"'])
check("check blanks", ts.checks("{n} min ago", "hace min", GL) == ["blanks differ: {n} / "])
check("check ok", ts.checks("Flood Watch", "Vigilancia de inundación", GL) == [])

calls = []


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def opener(req, timeout=None):
    data = urllib.parse.parse_qs(req.data.decode()) if req.data else {}
    calls.append((req.get_method(), req.full_url, data, req.headers.get("Authorization")))
    if req.full_url.endswith("/glossaries"):
        return Resp(json.dumps({"glossary_id": "g1"}).encode())
    if "/glossaries/" in req.full_url:
        return Resp(b"")
    fake = {"<x>{n}</x> min ago": "hace <x>{n}</x> min", "Flood Watch": "Vigilancia de inundación", "Creek readings as of <x>{time}</x>": "Lecturas a las <x>{time}</x>"}
    return Resp(json.dumps({"translations": [{"text": fake.get(t, "ES:" + t)} for t in data["text"]]}).encode())


rows = [dict(r) for r in out]
n = ts.run(rows, ts.DeepL("k:fx", opener=opener), GL, log=lambda *a: None)
by = {r["english"]: r for r in rows}
check("translated count", n == sum(1 for r in out if not r["spanish"]), n)
check("draft filled", by["{n} min ago"]["spanish"] == "hace {n} min", by["{n} min ago"]["spanish"])
check("reviewed untouched", by["Be ready"]["spanish"] == "Esté preparado")
check("glossary made and deleted", calls[0][1].endswith("/glossaries") and calls[-1][0] == "DELETE" and calls[-1][1].endswith("/glossaries/g1"))
tr = [c for c in calls if c[1].endswith("/translate")][0]
check("translate params", tr[2]["glossary_id"] == ["g1"] and tr[2]["tag_handling"] == ["xml"] and tr[2]["ignore_tags"] == ["x"]
      and tr[2]["formality"] == ["prefer_more"] and tr[3] == "DeepL-Auth-Key k:fx", tr[2])
check("check note added", "check:" in by["Flash Flood Watch"]["note"], by["Flash Flood Watch"]["note"])

# export / import through the document translator
with tempfile.TemporaryDirectory() as d:
    rows = [{"english": "Be ready", "spanish": "Esté preparado", "note": ""}, {"english": "{n} min ago", "spanish": "", "note": ""},
            {"english": "Flood Watch", "spanish": "", "note": ""}]
    ts.export_txt(rows, os.path.join(d, "a.txt"))
    with open(os.path.join(d, "a.txt"), encoding="utf-8") as f:
        txt = f.read()
    check("export", txt == "[[1]] {n} min ago\n[[2]] Flood Watch\n", txt)
    with open(os.path.join(d, "b.txt"), "w", encoding="utf-8") as f:
        f.write("[[1]] hace {n} min\n[[ 2 ]] Alerta de inundación\n[[0]] no\n")
    k = ts.import_txt(rows, os.path.join(d, "b.txt"), GL)
    check("import", k == 2 and rows[1]["spanish"] == "hace {n} min" and rows[0]["spanish"] == "Esté preparado")
    check("import check", "check:" in rows[2]["note"])

print("spanish tests:", "all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
