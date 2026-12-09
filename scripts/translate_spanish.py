"""DeepL drafts for lookups/spanish.csv (staff, 2026-12-09).

Fills the spanish column of every row that doesn't have one yet with a DeepL translation, as a draft for the reviewer.
It never touches a row that already has Spanish, so reviewed and corrected rows are safe. The pages show a draft only
with ?draft=1 until someone reviews it (checked_by and checked_on filled in).

  - lookups/spanish_glossary.csv goes to DeepL as a glossary, so the NWS alert names, the status words and the
    names kept in English come out the same way every time.
  - Blanks like {creek} or {n} are sent as <x>{creek}</x>, which DeepL leaves alone, so they come back unchanged.
  - Formal Spanish (usted) by default (--informal for tú).
  - After translating, any row whose Spanish is missing a glossary term, or a blank, gets a "check:" line in its note.

Two ways to run it:
  1. With the DeepL API: DEEPL_API_KEY set (a free key ends in ":fx"). The workflow .github/workflows/spanish.yml runs it
     with the repository secret DEEPL_API_KEY.
       python scripts/translate_spanish.py lookups/spanish.csv
  2. Without the API, through DeepL's document translator (deepl.com/translator/files):
       python scripts/translate_spanish.py lookups/spanish.csv --export to_deepl.txt
     translate to_deepl.txt there (English to Spanish) and save the result as from_deepl.txt, then
       python scripts/translate_spanish.py lookups/spanish.csv --import from_deepl.txt
     (the glossary isn't applied that way; the "check:" notes still flag the terms).

Options: --limit N (rows per run), --target ES (or ES-419 for Latin American Spanish, if your DeepL plan offers it).
"""

import csv
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spanish_phrases as sp  # noqa: E402

GLOSSARY = os.path.join(ROOT, "lookups", "spanish_glossary.csv")
BATCH = 40
BLANK = re.compile(r"\{\w+\}")


def api_base(key):
    return "https://api-free.deepl.com/v2/" if key.endswith(":fx") else "https://api.deepl.com/v2/"


def protect(s):
    return BLANK.sub(lambda m: "<x>" + m.group(0) + "</x>", s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def unprotect(s):
    s = re.sub(r"<x>\s*(\{\w+\})\s*</x>", r"\1", s)
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def read_glossary(path=GLOSSARY):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [(r["english"].strip(), r["spanish"].strip()) for r in csv.DictReader(f) if r.get("english") and r.get("spanish")]


def checks(english, spanish, glossary):
    """What the reviewer should look at: a glossary term not used, a blank lost or added."""
    out = []
    for en, es in glossary:
        if re.search(r"(?<!\w)" + re.escape(en) + r"(?!\w)", english, re.I) and es.lower() not in spanish.lower():
            out.append(f'"{en}" should be "{es}"')
    a, b = sorted(BLANK.findall(english)), sorted(BLANK.findall(spanish))
    if a != b:
        out.append("blanks differ: " + " ".join(a) + " / " + " ".join(b))
    return out


def mark(row, glossary):
    c = checks(row["english"], row["spanish"], glossary)
    note = re.sub(r"\s*check: .*$", "", row.get("note") or "")
    row["note"] = (note + " check: " + "; ".join(c)).strip() if c else note


class DeepL:
    def __init__(self, key, target="ES", formality="prefer_more", opener=None):
        self.key, self.target, self.formality = key, target, formality
        self.base = api_base(key)
        self.open = opener or urllib.request.urlopen
        self.glossary_id = None

    def call(self, path, data, method="POST"):
        req = urllib.request.Request(self.base + path, data=urllib.parse.urlencode(data, doseq=True).encode() if data is not None else None,
                                     method=method, headers={"Authorization": "DeepL-Auth-Key " + self.key,
                                                             "User-Agent": "OneShoreline-FEWS/1.0"})
        with self.open(req, timeout=60) as r:
            body = r.read()
            return json.loads(body) if body else {}

    def make_glossary(self, pairs):
        if not pairs:
            return None
        # one glossary per run, deleted afterwards (DeepL keeps a few per account)
        g = self.call("glossaries", {"name": "FEWS Spanish", "source_lang": "en", "target_lang": self.target.split("-")[0].lower(),
                                     "entries_format": "tsv", "entries": "\n".join(f"{a}\t{b}" for a, b in pairs)})
        self.glossary_id = g.get("glossary_id")
        return self.glossary_id

    def drop_glossary(self):
        if self.glossary_id:
            try:
                self.call("glossaries/" + self.glossary_id, None, method="DELETE")
            except (urllib.error.URLError, OSError):
                pass

    def translate(self, texts):
        data = {"text": [protect(t) for t in texts], "source_lang": "EN", "target_lang": self.target, "tag_handling": "xml",
                "ignore_tags": "x", "formality": self.formality}
        if self.glossary_id:
            data["glossary_id"] = self.glossary_id
        out = self.call("translate", data)
        return [unprotect(t["text"]) for t in out["translations"]]


def todo_rows(rows, limit=None):
    t = [r for r in rows if r["english"] and not r["spanish"]]
    return t[:limit] if limit else t


def export_txt(rows, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, r in enumerate(rows):
            if r["english"] and not r["spanish"]:
                f.write(f"[[{i}]] {r['english']}\n")


def import_txt(rows, path, glossary):
    n = 0
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            m = re.match(r"\s*\[\[\s*(\d+)\s*\]\]\s*(.+?)\s*$", line)
            if not m:
                continue
            i = int(m.group(1))
            if i < len(rows) and not rows[i]["spanish"]:
                rows[i]["spanish"] = m.group(2)
                mark(rows[i], glossary)
                n += 1
    return n


def run(rows, client, glossary, limit=None, log=print):
    todo = todo_rows(rows, limit)
    if not todo:
        log("nothing to translate")
        return 0
    client.make_glossary(glossary)
    try:
        for i in range(0, len(todo), BATCH):
            part = todo[i:i + BATCH]
            for r, es in zip(part, client.translate([r["english"] for r in part])):
                r["spanish"] = es
                mark(r, glossary)
            log(f"translated {min(i + BATCH, len(todo))} of {len(todo)}")
    finally:
        client.drop_glossary()
    return len(todo)


def main(argv):
    path = argv[1]
    rows = sp.read(path)
    glossary = read_glossary()
    if "--export" in argv:
        export_txt(rows, argv[argv.index("--export") + 1])
        print(f"{len(todo_rows(rows))} rows written for DeepL")
        return 0
    if "--import" in argv:
        n = import_txt(rows, argv[argv.index("--import") + 1], glossary)
        sp.write(path, rows)
        print(f"{n} drafts read in")
        return 0
    key = os.environ.get("DEEPL_API_KEY", "").strip()
    if not key:
        print("DEEPL_API_KEY not set; nothing translated (or use --export / --import)")
        return 0
    limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else None
    target = argv[argv.index("--target") + 1] if "--target" in argv else "ES"
    client = DeepL(key, target, "prefer_less" if "--informal" in argv else "prefer_more")
    try:
        n = run(rows, client, glossary, limit)
    finally:
        sp.write(path, rows)   # whatever was translated is kept, even if DeepL stopped part way
    print(f"{n} drafts added; {sum(1 for r in rows if 'check:' in (r.get('note') or ''))} rows have a check note")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
