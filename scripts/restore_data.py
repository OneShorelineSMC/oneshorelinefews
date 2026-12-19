#!/usr/bin/env python3
"""One-time recovery of the history lost on Dec 18, 2026 (staff, 2026-12-19).

At 12:05 PM on Dec 18, while GitHub and NOAA were both failing, one data run couldn't read the data branch. It started
from nothing and published empty logs over the season's history (storms, the Bayside comparison, the forecast log,
the status log, road closures and more). The last good copy is the data-branch commit from 10:40 AM that day, which
GitHub still serves by its id. The workflow puts that copy's files in OLD_DIR; this script merges them into OUT_DIR
(the files this run restored from the data branch) before the run's scripts work on them:

  logs (csv)       every old line, then the new lines not already in it
  state (json)     the old file with everything newer laid over it: dicts merged key by key, lists merged by their
                   id (storms by creek and start, readings by time), so nothing from either side is dropped
  the Bayside comparison, forecast review and alert review keep their own lists of past storms and alerts, so they
                   are merged the same way; this run's scripts then redo their season totals

It only acts while storm_tracker.json still starts after the old copy (the sign of the wipe), so once a run has
merged, later runs do nothing. Remove the workflow step and this file once the recovery is confirmed.

usage: restore_data.py OLD_DIR OUT_DIR
"""
import csv
import io
import json
import os
import sys

LOGS = ["status_log.csv", "rrfs_log.csv", "outlet_tides_log.csv"]
STATE = ["storm_tracker.json", "creeks_7day.json", "monthly_summary.json", "road_closures.json", "waves.json",
         "tide_tracker.json", "tide_tracker_history.json",
         "bayside.json", "rrfs_review.json", "alert_review.json"]   # these three keep their own storms and alerts
# keys the run recomputes from the merged data, or that describe only the latest run: the new value is kept
NEWEST = {"generated", "generated_utc", "summary", "creeks", "track", "open", "active", "problems", "tide_problems",
          "latest", "obs", "cwf", "runup", "ranks"}
# Not in NEWEST (staff 2026-12-19, the first merge got these wrong): tide_tracker.json stations[].proj is the season's
# record of NOAA's projections, and waves.json runup.history the beaches' daily record; both keep every day.
REPAIR_UNTIL = "2027-02-01"   # repair_history() stops after this date


def item_key(x):
    if isinstance(x, list) and x:
        return ("t", json.dumps(x[0]))
    if isinstance(x, dict):
        if "id" in x:
            return ("id", json.dumps(x["id"]))
        if "creek" in x and "start" in x:
            return ("storm", x["creek"], x["start"])
        if "key" in x:
            return ("key", json.dumps(x["key"]))
        if "month" in x:
            return ("month", json.dumps(x["month"]))
        if "start" in x:
            return ("start", json.dumps(x.get("creek")), json.dumps(x["start"]))
        return None
    return ("v", json.dumps(x))


def merge(old, new, key=None):
    if new is None:
        return old
    if key in NEWEST:
        return new
    if isinstance(old, dict) and isinstance(new, dict):
        out = dict(old)
        for k, v in new.items():
            out[k] = merge(old[k], v, k) if k in old else v
        return out
    if isinstance(old, list) and isinstance(new, list):
        keys_o = [item_key(x) for x in old]
        keys_n = [item_key(x) for x in new]
        if not old or not new or None in keys_o or None in keys_n:
            return new if new else old
        idx = {k: i for i, k in enumerate(keys_o)}
        out = list(old)
        for k, x in zip(keys_n, new):
            if k in idx:
                out[idx[k]] = merge(out[idx[k]], x)
            else:
                idx[k] = len(out)
                out.append(x)
        if keys_n[0][0] == "t":   # readings by time: keep them in order
            out.sort(key=lambda p: str(p[0]))
        return out
    return new


def merge_state(name, old, new):
    m = merge(old, new)
    if name == "waves.json":   # runup: today's forecast is the new one; its history keeps every day
        oh = ((old.get("runup") or {}).get("history")) or {}
        if isinstance(m.get("runup"), dict):
            m["runup"]["history"] = merge(oh, (m["runup"].get("history") or {}))
    if name == "storm_tracker.json":
        m["since"] = min(str(old.get("since") or "9"), str(new.get("since") or "9"))
        m["storms"].sort(key=lambda s: (s.get("start", ""), s.get("creek", "")), reverse=True)
    if name == "road_closures.json":
        m["log_started"] = min(str(old.get("log_started") or "9"), str(new.get("log_started") or "9"))
    return m


def merge_log(old_text, new_text):
    o = old_text.splitlines()
    n = new_text.splitlines()
    if not o:
        return new_text
    if not n:
        return old_text
    have = set(o)
    body = [line for line in n[1:] if line not in have]
    if o[0] != n[0]:   # a changed header: keep the new header, and only old rows with the same number of columns
        ncols = len(next(csv.reader(io.StringIO(n[0]))))
        keep = [line for line in o[1:] if len(next(csv.reader(io.StringIO(line)), [])) == ncols]
        return "\n".join([n[0]] + keep + body) + "\n"
    return "\n".join(o + body) + "\n"


def wiped(old_dir, out_dir):
    try:
        o = json.load(open(os.path.join(old_dir, "storm_tracker.json")))
        n = json.load(open(os.path.join(out_dir, "storm_tracker.json")))
    except (OSError, ValueError):
        return False
    return str(n.get("since") or "") > str(o.get("since") or "")


def repair_history(old_dir, out_dir, today=None):
    """The two records the first merge (Dec 19) replaced instead of merging: each tide gauge's projection record
    (tide_tracker.json stations[].proj) and each beach's runup history (waves.json runup.history). Adds back every day
    the old copy has and the current file lacks; days already there are kept as they are. Runs every time until
    REPAIR_UNTIL (the scripts trim their own windows afterwards, so an old day is never kept past them)."""
    import datetime as dt
    if (today or dt.date.today().isoformat()) >= REPAIR_UNTIL:
        return 0
    n = 0
    po, pn = os.path.join(old_dir, "tide_tracker.json"), os.path.join(out_dir, "tide_tracker.json")
    if os.path.exists(po) and os.path.exists(pn):
        o, t = json.load(open(po, encoding="utf-8")), json.load(open(pn, encoding="utf-8"))
        old_st = {s.get("id"): s for s in o.get("stations") or []}
        for s in t.get("stations") or []:
            op = (old_st.get(s.get("id")) or {}).get("proj") or {}
            add = {d: v for d, v in op.items() if d not in (s.get("proj") or {})}
            if add:
                s["proj"] = dict(sorted({**add, **(s.get("proj") or {})}.items()))
                n += len(add)
        if n:
            with open(pn, "w", encoding="utf-8") as f:
                json.dump(t, f, separators=(",", ":"))
            print(f"restore_data: tide_tracker.json: {n} projection days added back")
    m = 0
    po, pn = os.path.join(old_dir, "waves.json"), os.path.join(out_dir, "waves.json")
    if os.path.exists(po) and os.path.exists(pn):
        o, w = json.load(open(po, encoding="utf-8")), json.load(open(pn, encoding="utf-8"))
        oh = ((o.get("runup") or {}).get("history")) or {}
        if isinstance(w.get("runup"), dict):
            nh = w["runup"].setdefault("history", {})
            for b, days in oh.items():
                add = {d: v for d, v in days.items() if d not in (nh.get(b) or {})}
                if add:
                    nh[b] = dict(sorted({**add, **(nh.get(b) or {})}.items()))
                    m += len(add)
        if m:
            with open(pn, "w", encoding="utf-8") as f:
                json.dump(w, f, separators=(",", ":"))
            print(f"restore_data: waves.json: {m} beach-days of runup history added back")
    return n + m


def main(old_dir, out_dir):
    repair_history(old_dir, out_dir)
    if not wiped(old_dir, out_dir):
        print("restore_data: nothing more to do (storm_tracker.json already reaches back to the old copy)")
        return 0
    for name in LOGS:
        po, pn = os.path.join(old_dir, name), os.path.join(out_dir, name)
        if not os.path.exists(po):
            continue
        old = open(po, encoding="utf-8").read()
        new = open(pn, encoding="utf-8").read() if os.path.exists(pn) else ""
        text = merge_log(old, new)
        with open(pn, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print(f"restore_data: {name}: {len(old.splitlines())} old + {len(new.splitlines())} new lines -> {len(text.splitlines())}")
    for name in STATE:
        po, pn = os.path.join(old_dir, name), os.path.join(out_dir, name)
        if not os.path.exists(po):
            continue
        old = json.load(open(po, encoding="utf-8"))
        new = json.load(open(pn, encoding="utf-8")) if os.path.exists(pn) else {}
        m = merge_state(name, old, new)
        with open(pn, "w", encoding="utf-8") as f:
            json.dump(m, f, separators=(",", ":"))
        print(f"restore_data: {name}: merged ({os.path.getsize(po)} + {len(json.dumps(new))} bytes -> {os.path.getsize(pn)})")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
