"""
Storm tracker (staff page StormTracker.html): each rain event at each creek, and a season summary per creek.

Runs in the data job after fetch_onerain.py, reading the fresh creeks.json (the last 50 hours of every creek gauge).
creeks.json only reaches back 50 hours, so this keeps its own record in storm_tracker.json on the data branch:

  ledger    the last KEEP_DAYS days, hour by hour: rain at each rain gauge (inches in the hour, raw reports summed),
            each creek level gauge's highest reading in the hour.
  days      the water year (from Oct 1), day by day: rain at each rain gauge, each level gauge's highest reading, each
            creek's highest status, and how often each gauge was reporting.
  storms    finished storms, written once and then kept as they are (with their hourly series, for the graphs).
  open      storms still going (or ended less than STORM_DRY_HOURS + STORM_RESPONSE_HOURS ago), redone every run.

A storm at a creek (the same rules for every creek, and for the history the archive fills in later):
  - an hour is wet when any of the creek's rain gauges (its own and its supporting gauges) has at least STORM_WET_IN;
  - wet hours less than STORM_DRY_HOURS apart belong to the same storm; it starts at its first wet hour and ends at
    its last;
  - it counts when one of the creek's gauges has at least STORM_MIN_IN in it;
  - the creek's response is read from the storm's start to STORM_RESPONSE_HOURS after its end (the creek peaks after
    the rain), and a storm is closed (frozen) once that time has passed and no new rain has joined it.
For each rain gauge: total and the peak 15 min, 30 min, 1, 3, 6, 12 and 24 hr amounts, each rated against NOAA Atlas 14
at that gauge (lookups/rain_frequency.csv: level 1-3 = Heavy / Very heavy / Intense, and a rough storm size in years).
15 and 30 minutes come from the data job's own rolling totals, sampled every run while the storm is open.
For each level gauge: peak and when, hours at or above each flood level, rising fast seen, and the lag from the
heaviest hour of rain to the peak. For the creek: its highest status during the storm, and gauges that went quiet.

The tide (staff, 2026-11-14): each creek's NOAA tide gauge (creeks.json "tide"; the coast creeks, which have none, use
Monterey 9413450) is read hourly into the same record, measured ("tide:<id>", the 6-minute reading on each hour) and
the tide table ("tidepred:<id>"), at most every TIDE_EVERY_MIN minutes. Each storm then gets the Bay or ocean during
it: the highest water and when, the tide table then, how far the water ran above the table (the storm push), hours above
the average high tide (MHHW) and above the gauge's flood levels (from tide_tracker.json), and how far the creek's peak
was from the day's high tide. Rain and a high tide together are what floods the tidal creeks.

SFO airport (staff, 2026-11-18; Storm Tracker only): the National Weather Service's station at San Francisco International
Airport (KSFO, about 1.5 miles from San Bruno Creek's First Avenue gauge) is read hourly from api.weather.gov into the same
record ("sfo:KSFO", rain in each hour), at most every SFO_EVERY_MIN minutes. Each San Bruno storm gets SFO's total and
its wettest 1, 3, 6, 12 and 24 hours, as a check on First Avenue (and when First Avenue goes quiet). SFO reports hourly,
so it can't show the 15- and 30-minute bursts; it isn't rated or used for a storm's size or status.

Settings (lookups/settings.csv; the same ranges as lookups.js): STORM_DRY_HOURS, STORM_MIN_IN, STORM_WET_IN,
STORM_RESPONSE_HOURS. Basis: lookups/THRESHOLDS_BASIS.md §12.

Usage: python storm_tracker.py CREEKS.json STORM_TRACKER.json [--tide-tracker TIDE_TRACKER.json] [--no-tides]
"""

import csv
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creek_signals import load_rain_frequency, storm_years   # noqa: E402
import tide_tracker as TT   # noqa: E402   (NOAA requests)

LOOKUPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lookups")
SETTINGS = {"STORM_DRY_HOURS": [6, 1, 48], "STORM_MIN_IN": [0.1, 0.01, 2], "STORM_WET_IN": [0.01, 0.01, 0.2],
            "STORM_RESPONSE_HOURS": [12, 0, 48]}
KEEP_DAYS = 10                          # hourly record kept (a storm can't be longer than this and still be found)
PEAK_HOURS = [1, 2, 3, 6, 12, 24, 48]   # peak rain windows read from the hourly record (48 h: staff 2026-11-19; 2 h: 2026-12-30,
                                        # the Atlas 14 window the live readings rate, so the storm record has it too)
PEAK_MIN_FT = 0.5                       # a creek peak within a storm stands out by at least this much...
PEAK_MIN_SHARE = 0.25                   # ...and this share of the storm's range (see creek_peaks)
PEAK_MAX = 4                            # most peaks listed per gauge
SUB_HOURLY = ["15", "30"]               # and from the data job's rolling totals (minutes)
# every window, also read minute to minute from the gauge's own reports while the storm is open (staff 2026-12-29: Dec 29's
# 0.56 in in 15 minutes fell 6:47-7:02 PM, across the hour, so the wettest clock hour was 0.72 in and the wettest 60
# minutes 1.08 in); a storm's peak is the larger of the two. creeks.json keeps 50 hours, so this is kept between runs.
SLIDE_MIN = [15, 30, 60, 120, 180, 360, 720, 1440, 2880]


TIPS_MAX = 3000   # reports kept per gauge per storm (a 6-inch storm is 150 tips of 0.04 in)


def merge_tips(old, points, start, end):
    """A rain gauge's own reports through an open storm, kept between runs (staff 2026-12-29: a cumulative rain graph on
    the storm record). creeks.json holds 50 hours, so reports from before its first reading are kept from earlier runs;
    from that time on this run's copy wins (OneRain can revise a reading, as it did for First Avenue on Dec 29).
    [[local time, inches], ...], only reports with rain, in the storm's hours (start < t <= end + 1 hour)."""
    pts = [p for p in points or [] if p and p[0]]
    if not pts:
        return old or []
    first = min(p[0] for p in pts)
    hi = end + dt.timedelta(hours=1)
    new = [[p[0], round(float(p[1]), 3)] for p in sorted(pts, key=lambda p: p[0])
           if p[1] is not None and float(p[1]) > 0 and start < parse_t(p[0]) <= hi]
    keep = [t for t in (old or []) if t[0] < first and start < parse_t(t[0]) <= hi]
    return (keep + new)[-TIPS_MAX:]


def sliding_peaks(points, start, end, minutes=SLIDE_MIN):
    """{str(m): the most rain in any m minutes} from one rain gauge's reports (creeks.json points: [local time, inches,
    ...]; a report is the rain since the one before) that fall in the storm's hours (a report at 10:00 is the 9:00
    hour's, so start < t <= end + 1 hour)."""
    pts = sorted((parse_t(p[0]), float(p[1])) for p in points or [] if p and p[1] is not None and float(p[1]) > 0)
    pts = [(t, v) for t, v in pts if start < t <= end + dt.timedelta(hours=1)]
    out = {}
    for m in minutes:
        w, best, lo, run = dt.timedelta(minutes=m), 0.0, 0, 0.0
        for t, v in pts:
            run += v
            while pts[lo][0] <= t - w:
                run -= pts[lo][1]; lo += 1
            best = max(best, run)
        if best > 0:
            out[str(m)] = round(best, 3)
    return out
STATUS_RANK = {"none": 0, "alert": 1, "ready": 2, "likely": 3}   # offline / delayed don't count
HFMT = "%Y-%m-%d %H:00"
TIDE_EVERY_MIN = 55                     # NOAA tide read at most this often (the record is hourly)
COAST_TIDE = "9413450"                  # Monterey: the coast creeks have no tide gauge of their own
SFO_STATION = "KSFO"                    # NWS station at San Francisco International Airport
SFO_CREEKS = ("sanbruno",)              # storms that get SFO's rain alongside their own gauges
SFO_EVERY_MIN = 55
NWS_API = "https://api.weather.gov"
TIDE_NAMES = {"9414523": "Redwood City", "9414750": "Alameda", "9414290": "San Francisco", "9413450": "Monterey"}


def load_settings(path=os.path.join(LOOKUPS, "settings.csv")):
    vals = {k: v[0] for k, v in SETTINGS.items()}
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                k = (r.get("key") or "").strip()
                if k in SETTINGS:
                    try:
                        v = float((r.get("value") or "").strip())
                    except ValueError:
                        continue
                    if SETTINGS[k][1] <= v <= SETTINGS[k][2]:
                        vals[k] = v
    except OSError:
        pass
    return vals


def parse_t(s):
    return dt.datetime.strptime(s[:16], "%Y-%m-%d %H:%M")


def hkey(t):
    return t.strftime(HFMT)


def water_year_start(d):
    return dt.date(d.year if d.month >= 10 else d.year - 1, 10, 1)


def wy_label(start):
    return "WY%d" % (start.year + 1)


def creek_gauges(c):
    """(rain gauges, level gauges) of a creek: [{"key", "label", "number", ...}]."""
    rain = [dict(g, support=False) for g in c.get("rain", [])] + [dict(g, support=True) for g in c.get("rain_support", [])]
    return rain, list(c.get("stages", []))


# --------------------------------------------------------------------------------------------- the hourly record
def merge_ledger(ledger, sensors, now):
    """Adds the hours creeks.json covers to the record: rain summed per hour, levels the highest per hour. creeks.json
    covers every hour after its first reading fully, so those hours are replaced (a late report fixes an hour, and a
    rain hour with no reports is dry); the first, partial hour only adds to what the record has."""
    for key, e in sensors.items():
        pts = [(parse_t(p[0]), p[1]) for p in e.get("points") or [] if p and p[1] is not None]
        lt = e.get("latest")
        if lt and lt[0] and lt[1] is not None and (not pts or parse_t(lt[0]) > pts[-1][0]):
            pts.append((parse_t(lt[0]), lt[1]))
        pts = sorted(p for p in pts if p[0] <= now + dt.timedelta(minutes=10))
        if not pts:
            continue
        rain = str(e.get("kind", "")).startswith("rain")
        rec = ledger.setdefault(key, {"kind": "rain" if rain else "level", "h": {}})
        hours = {}
        for t, v in pts:
            # a rain report at 10:00 is the rain of 9:00-10:00; one at 10:05 is in the 10:00 hour
            h = (t - dt.timedelta(minutes=1) if rain else t).replace(minute=0, second=0)
            v = float(v)
            hours[h] = hours.get(h, 0.0) + max(v, 0.0) if rain else max(hours.get(h, v), v)
        first = min(hours)
        if rain:   # hours after the first: replaced (no reports = dry)
            for k in [k for k in rec["h"] if parse_t(k) > first]:
                del rec["h"][k]
        for h, v in hours.items():
            k, v = hkey(h), round(v, 3 if rain else 2)
            if h == first and k in rec["h"]:
                v = max(v, rec["h"][k])
            if rain and v <= 0:
                rec["h"].pop(k, None)   # dry hours aren't stored
            else:
                rec["h"][k] = v
    cut = hkey(now - dt.timedelta(days=KEEP_DAYS))
    for rec in ledger.values():
        rec["h"] = {k: v for k, v in rec["h"].items() if k >= cut}
    return ledger


def hours_of(ledger, key):
    return {parse_t(k): v for k, v in (ledger.get(key) or {}).get("h", {}).items()}


# --------------------------------------------------------------------------------------------- the tide
def tide_station(c):
    return str(c.get("tide") or COAST_TIDE)


def update_tides(out, stations, now, fetch=None, every=TIDE_EVERY_MIN, log=print):
    """Adds NOAA's measured water (highest in each hour) and the tide table (hourly) at each station to the hourly
    record, at most every `every` minutes. A station NOAA can't serve is skipped; the record keeps what it had."""
    last = out.get("tide_fetched")
    if last and now - parse_t(last) < dt.timedelta(minutes=every):
        return []
    fetch = fetch or TT.get_json
    problems = []
    for st in sorted(stations):
        try:
            # the first read goes back 5 days, so storms that closed just before the tide was added get theirs too
            first = not (out["ledger"].get("tide:" + st) or {}).get("h")
            back = dt.timedelta(days=5) if first else dt.timedelta(hours=8)
            meas = TT.noaa("water_level", st, now - back, now, fetch)
            pred = TT.noaa("predictions", st, now - (dt.timedelta(days=5) if first else dt.timedelta(days=1)), now + dt.timedelta(days=2), fetch, interval="h")
        except Exception as e:  # noqa: BLE001 - NOAA down or the station out: keep what we have
            problems.append("tide %s: %s" % (st, str(e)[:120]))
            continue
        m = out["ledger"].setdefault("tide:" + st, {"kind": "tide", "h": {}})
        for t, v, _ in meas:   # the reading on the hour, to compare with the tide table's hourly values
            if t[14:16] == "00":
                m["h"][t[:13] + ":00"] = round(v, 2)
        pr = out["ledger"].setdefault("tidepred:" + st, {"kind": "tidepred", "h": {}})
        for t, v, _ in pred:
            if t[14:16] == "00":
                pr["h"][t[:13] + ":00"] = round(v, 2)
    out["tide_fetched"] = now.strftime("%Y-%m-%d %H:%M")
    for p in problems:
        log("  " + p)
    return problems


def update_sfo(out, now, fetch=None, every=SFO_EVERY_MIN, log=print):
    """Adds SFO's hourly rain (NWS observations, precipitationLastHour) to the hourly record, at most every `every`
    minutes; the first read goes back 6 days, later ones 12 hours. An observation at 10:56 covers 9:56-10:56 and goes in
    the 10:00 hour (Pacific). Hours with no rain aren't stored. Problems leave the record as it was."""
    last = out.get("sfo_fetched")
    if last and now - parse_t(last) < dt.timedelta(minutes=every):
        return []
    from zoneinfo import ZoneInfo
    pac, utc = ZoneInfo("America/Los_Angeles"), dt.timezone.utc
    rec = out["ledger"].setdefault("sfo:" + SFO_STATION, {"kind": "rain", "h": {}})
    # SFO's wind each hour, [degrees from, mph] (staff 2026-11-21: does First Avenue get more rain than SFO when storms come
    # through the San Bruno Gap? bayside_compare.py)
    wrec = out["ledger"].setdefault("sfowind:" + SFO_STATION, {"kind": "wind", "h": {}})
    back = dt.timedelta(hours=12) if (rec.get("h") or out.get("sfo_fetched")) and wrec.get("h") else dt.timedelta(days=6)
    start = (now - back).replace(tzinfo=pac).astimezone(utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        j = (fetch or TT.get_json)("%s/stations/%s/observations?start=%s" % (NWS_API, SFO_STATION, start))
    except Exception as e:  # noqa: BLE001 - NWS down: keep what we have
        log("  SFO: %s" % str(e)[:120])
        return ["SFO: %s" % str(e)[:120]]
    hours, wind = {}, {}
    for f in (j or {}).get("features") or []:
        pr = f.get("properties") or {}
        t, q = pr.get("timestamp"), pr.get("precipitationLastHour") or {}
        if not t:
            continue
        tl = dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(pac).replace(tzinfo=None)
        if tl.minute < 45:   # specials between hourly reports: their amount is part of the next hourly one
            continue
        h = tl.replace(minute=0, second=0, microsecond=0)
        v = q.get("value")
        mm = str(q.get("unitCode", "")).endswith("mm")
        hours[h] = round((v / 25.4 if mm else v), 3) if isinstance(v, (int, float)) else hours.get(h, 0.0)
        wd, ws = (pr.get("windDirection") or {}).get("value"), pr.get("windSpeed") or {}
        if isinstance(wd, (int, float)) and isinstance(ws.get("value"), (int, float)):
            u = str(ws.get("unitCode", ""))
            mph = ws["value"] * (0.621371 if u.endswith("km_h-1") else 2.23694 if u.endswith("m_s-1") else 1.150779 if "kn" in u else 1)
            wind[h] = [int(round(wd)) % 360, round(mph, 1)]
    for h, v in hours.items():
        if v and v > 0:
            rec["h"][hkey(h)] = v
        else:
            rec["h"].pop(hkey(h), None)
    for h, w in wind.items():
        wrec["h"][hkey(h)] = w
    update_sfo_cli(out, fetch, log)
    out["sfo_fetched"] = now.strftime("%Y-%m-%d %H:%M")
    return []


def update_sfo_cli(out, fetch=None, log=print, n=None):
    """SFO's official daily rain from the NWS Daily Climate Report (CLI) into out["sfo_cli"] {date: inches} (staff
    2026-11-21: the hourly observations miss some hours, so SFO's storm totals ran low, Nov 18: 2.28 in from the hours
    against 2.79 official). A report for a day that has ended ("YESTERDAY") replaces the same-day one ("TODAY"); T
    (trace) is 0. Problems leave it as it was."""
    import re
    cli = out.setdefault("sfo_cli", {})
    final = out.setdefault("sfo_cli_final", [])
    n = n or (4 if cli else 30)   # the first read goes back about two weeks (NWS keeps the recent reports)
    try:
        lst = (fetch or TT.get_json)("%s/products/types/CLI/locations/SFO" % NWS_API)
        for it in ((lst or {}).get("@graph") or [])[:n]:
            t = ((fetch or TT.get_json)(it["@id"]) or {}).get("productText") or ""
            d = re.search(r"CLIMATE SUMMARY FOR ([A-Z]+) (\d+) (\d{4})", t)
            p = re.search(r"PRECIPITATION \(IN\)[\s\S]*?(YESTERDAY|TODAY)\s+([0-9.]+|T)\b", t)
            if not d or not p:
                continue
            day = dt.datetime.strptime("%s %s %s" % d.groups(), "%B %d %Y").strftime("%Y-%m-%d")
            if day in final and p.group(1) == "TODAY":
                continue
            cli[day] = 0.0 if p.group(2) == "T" else float(p.group(2))
            if p.group(1) == "YESTERDAY" and day not in final:
                final.append(day)
        out["sfo_cli_final"] = sorted(final)[-60:]
    except Exception as e:  # noqa: BLE001 - NWS down: keep what we have
        log("  SFO CLI: %s" % str(e)[:120])


def sfo_for(start, end, ledger):
    """SFO's rain in a storm: total, and the wettest 1-24 hours (inches); None when the record doesn't cover it."""
    rec = ledger.get("sfo:" + SFO_STATION)
    if not rec:
        return None
    s = hours_of(ledger, "sfo:" + SFO_STATION)
    out = {"station": SFO_STATION, "label": "SFO airport (NWS)", "total": round(sum(v for h, v in s.items() if start <= h <= end), 2), "peaks": {}}
    for hrs in PEAK_HOURS:
        v, at = window_peak(s, start, end, hrs)
        out["peaks"][str(hrs * 60)] = {"in": v, "at": hkey(at) if at else None}
    return out


def tide_levels(tide_tracker):
    """{station: [{"key", "ft", "label"}]} from tide_tracker.json (MHHW, NOAA minor flooding, 1-year, flood level)."""
    out = {}
    for s in (tide_tracker or {}).get("stations") or []:
        out[str(s.get("id"))] = [{"key": l.get("key"), "ft": l.get("ft"), "label": l.get("label")} for l in s.get("levels") or []
                                 if l.get("ft") is not None]
    if not out:   # no tide tracker yet: MHHW from lookups/tide_stations.csv
        try:
            with open(os.path.join(LOOKUPS, "tide_stations.csv"), newline="", encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    try:
                        out[r["station"].strip()] = [{"key": "mhhw", "ft": float(r["mhhw_navd88_ft"]), "label": "MHHW (average high tide)"}]
                    except (KeyError, ValueError):
                        pass
        except OSError:
            pass
    return out


def storm_tide(c, start, resp_end, ledger, levels, creek_peak=None):
    """The tide during a storm, from the storm's start to the end of the creek's response."""
    stn = tide_station(c)
    meas = {h: v for h, v in hours_of(ledger, "tide:" + stn).items() if start - dt.timedelta(hours=6) <= h <= resp_end}
    pred = {h: v for h, v in hours_of(ledger, "tidepred:" + stn).items() if start - dt.timedelta(hours=6) <= h <= resp_end}
    inside = {h: v for h, v in meas.items() if start <= h <= resp_end}
    out = {"station": stn, "name": TIDE_NAMES.get(stn, stn), "coast": stn == COAST_TIDE, "peak": None}
    lv = levels.get(stn) or []
    out["levels"] = [{"key": l["key"], "label": l["label"], "ft": l["ft"], "hours": sum(1 for v in inside.values() if v >= l["ft"])} for l in lv]
    if not inside:
        return out
    ph = max(inside, key=lambda h: (inside[h], -h.timestamp()))
    push = {h: round(v - pred[h], 2) for h, v in inside.items() if h in pred}
    out.update({"peak": inside[ph], "peak_at": hkey(ph), "table_at_peak": pred.get(ph),
                "push_at_peak": push.get(ph), "push_max": max(push.values()) if push else None,
                "push_mean": round(sum(push.values()) / len(push), 2) if push else None,
                "hours": len(inside)})
    mh = next((l["ft"] for l in lv if l["key"] == "mhhw"), None)
    if mh is not None:
        out["above_mhhw"] = round(inside[ph] - mh, 2)
    # the creek's peak against the nearest tide peak (the highest hour within 6 hours of it): + = after the tide
    if creek_peak is not None:
        near = {h: v for h, v in meas.items() if abs((h - creek_peak).total_seconds()) <= 6 * 3600}
        if near:
            th = max(near, key=lambda h: (near[h], -h.timestamp()))
            out["creek_vs_tide_hours"] = round((creek_peak - th).total_seconds() / 3600, 1)
            out["tide_at_creek_peak"] = meas.get(creek_peak)
    out["series"] = [[hkey(h), meas.get(h), pred.get(h)] for h in sorted(set(meas) | set(pred))]
    return out


def peak_tide(c, ledger, at, levels):
    """The tide at one creek peak (staff 2026-11-19: each peak with its rain, level and tide): the water then and against
    the tide table, the nearest high water within 6 hours and how many hours the creek peaked after it (+) or before
    (-), and that high water against the average high tide (MHHW)."""
    stn = tide_station(c)
    meas, pred = hours_of(ledger, "tide:" + stn), hours_of(ledger, "tidepred:" + stn)
    near = {h: v for h, v in meas.items() if abs((h - at).total_seconds()) <= 6 * 3600}
    if not near and at not in meas:
        return None
    out = {"ft": meas.get(at), "vs_table": round(meas[at] - pred[at], 2) if at in meas and at in pred else None}
    if near:
        th = max(near, key=lambda h: (near[h], -h.timestamp()))
        out.update({"high_ft": near[th], "high_at": hkey(th), "creek_after_high_hours": round((at - th).total_seconds() / 3600, 1)})
        mh = next((l["ft"] for l in (levels.get(stn) or []) if l["key"] == "mhhw"), None)
        if mh is not None:
            out["high_vs_mhhw"] = round(near[th] - mh, 2)
    return out


# --------------------------------------------------------------------------------------------- storms
def find_storms(rain_series, S):
    """[(first wet hour, last wet hour)] from the creek's rain gauges' hourly rain."""
    wet = sorted({h for s in rain_series for h, v in s.items() if v >= S["STORM_WET_IN"] - 1e-9})
    out, gap = [], dt.timedelta(hours=S["STORM_DRY_HOURS"])
    for h in wet:
        if out and h - out[-1][1] < gap:
            out[-1][1] = h
        else:
            out.append([h, h])
    return [tuple(x) for x in out]


def drop_repeats(storms):
    """Storms with any repeats taken out, in their order. When a storm's first hours leave the hourly record (after
    KEEP_DAYS), what is left of it is found again as a storm that starts later; it overlaps the storm already written,
    so it is a repeat. Of the storms at a creek that overlap, the one that starts first is kept."""
    drop = set()
    by_creek = {}
    for s in storms:
        by_creek.setdefault(s["creek"], []).append(s)
    for ss in by_creek.values():
        kept = []
        for s in sorted(ss, key=lambda s: s["start"]):
            if any(k["start"] <= s["end"] and s["start"] <= k["end"] for k in kept):
                drop.add(id(s))
            else:
                kept.append(s)
    return [s for s in storms if id(s) not in drop]


def window_peak(series, start, end, hours):
    """Largest rain in any `hours` consecutive hours within [start, end], and the hour that window ends."""
    best, best_end, h = 0.0, None, start
    while h <= end + dt.timedelta(hours=hours - 1):
        s = sum(series.get(h - dt.timedelta(hours=i), 0) for i in range(hours) if start <= h - dt.timedelta(hours=i) <= end)
        if s > best + 1e-9:
            best, best_end = s, h
        h += dt.timedelta(hours=1)
    return round(best, 2), best_end


def rate(freq, minutes, depth):
    """{"level": 0-3, "years": rough storm size} for a depth over `minutes` at a gauge (None without Atlas 14 values)."""
    if not freq or depth is None:
        return None
    lv = freq.get("levels", {}).get(minutes)
    by = freq.get("minutes", {}).get(minutes)
    if not lv:
        return None
    level = 3 if depth >= lv[2] else 2 if depth >= lv[1] else 1 if depth >= lv[0] else 0
    return {"level": level, "years": storm_years(by, depth) if by and depth > 0 else None}


def creek_peaks(series, min_ft=PEAK_MIN_FT, share=PEAK_MIN_SHARE, most=PEAK_MAX):
    """Separate peaks of the creek within one storm (staff 2026-11-19: San Bruno rose to about 4.2 ft at 10 AM, fell to
    0.5 ft, then rose to 4.7 ft at midnight, all one storm because a stray tip bridged the dry hours). series: sorted
    [(hour, level)]. A peak is an hour at least as high as its neighbors that stands out: the creek fell by at least
    max(min_ft, share of the storm's range) between it and any higher peak, on both sides; with no higher hour after it,
    only the rise to it counts (the creek may still be rising, or not have fallen yet). Returns [(i_peak, i_trough_before)], in time
    order, at most `most` (the highest kept)."""
    v = [x[1] for x in series]
    n = len(v)
    if n < 3:
        return []
    need = max(min_ft, share * (max(v) - min(v)))
    out = []
    for i in range(n):
        if (i > 0 and v[i] <= v[i - 1]) or (i < n - 1 and v[i] < v[i + 1]):
            continue   # not a high point (a flat top counts once, at its first hour)
        j = i - 1   # back to the nearest higher hour (or the start): the low point on the way
        while j >= 0 and v[j] <= v[i]:
            j -= 1
        left = range(j + 1, i)
        k = i + 1   # ahead to the nearest higher hour (or the end)
        while k < n and v[k] <= v[i]:
            k += 1
        right = range(i + 1, k)
        if not left:
            continue   # the storm started at its high: nothing rose to it
        at_l = min(left, key=lambda x: (v[x], -x))
        if k >= n:
            prom = v[i] - v[at_l]   # nothing higher after it: judged by the rise to it (the fall may still be coming)
        else:
            prom = v[i] - max(v[at_l], min(v[x] for x in right))
        if prom >= need - 1e-9:
            out.append((i, at_l))
    return sorted(sorted(out, key=lambda x: -v[x[0]])[:most])


def rarest_of(peaks, f):
    """The rarest window: the highest level, then the largest storm size in years (the order the Storm Desk and the
    monthly summary use; 2026-12-30), then the most above its Atlas 14 1-year depth (windows tied at the 100-year cap),
    then the shorter window. {level, minutes, years}."""
    best = None
    for m, p in peaks.items():
        r = p["rate"]
        if not (r and r["level"]):
            continue
        key = (r["level"], r.get("years") or 0, p["in"] / max(f["levels"][int(m)][0], 1e-6), -int(m))
        if best is None or key > best[0]:
            best = (key, m, r)
    return {"level": best[2]["level"], "minutes": int(best[1]), "years": best[2].get("years")} if best else None


# --------------------------------------------------------------------------------------------- recounts
# Storms that closed before the minute-to-minute peaks (Dec 29, 2026) keep peaks read from clock hours and the data job's
# sampled 15- and 30-minute totals, which can miss a burst that crosses the hour. lookups/storm_recounts.csv holds a
# gauge's own reports for such a storm (OneRain, to the second); each closed storm listed there gets its rain peaks and
# storm sizes recounted once with sliding_peaks and rate, the larger of the old and new figure kept (as build_storm does),
# and is marked "recounted". Nothing else in the record changes.
RECOUNTS = os.path.join(LOOKUPS, "storm_recounts.csv")


def load_recounts(path=RECOUNTS):
    """{(creek, storm start, gauge): {"points": [[local time, inches]], "on": date, "source": text}}"""
    out = {}
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                try:
                    k = (r["creek"].strip(), r["storm_start"].strip(), r["gauge"].strip())
                    t, v = r["time"].strip(), float(r["inches"])
                    parse_t(t)
                except (KeyError, ValueError, AttributeError):
                    continue
                if v <= 0:
                    continue
                e = out.setdefault(k, {"points": [], "on": (r.get("checked_on") or "").strip(), "source": (r.get("source") or "").strip()[:200]})
                e["points"].append([t, v])
    except OSError:
        pass
    return out


def recount_storm(st, recs, freq):
    """Recount a closed storm's rain peaks from a gauge's own reports (see RECOUNTS). True if anything changed."""
    start, end, changed = parse_t(st["start"]), parse_t(st["end"]), False
    for r in st.get("rain") or []:
        e = recs.get((st["creek"], st["start"], r["key"]))
        if not e or (r.get("recounted") or {}).get("on") == e["on"]:
            continue
        f = freq.get(str(r.get("number"))) if freq else None
        sl, total = sliding_peaks(e["points"], start, end), r.get("total") or 0
        peaks, was = dict(r.get("peaks") or {}), {}
        for m in SUB_HOURLY + [str(h * 60) for h in PEAK_HOURS]:
            old = (peaks.get(m) or {}).get("in")
            v = round(max(old or 0, min(sl.get(m, 0), total)), 2)
            if v <= 0:
                continue
            if old != v:
                was[m] = old
            peaks[m] = {"in": v, "rate": rate(f, int(m), v)}   # storm sizes from today's Atlas 14 table
        r["peaks"], r["rarest"] = peaks, rarest_of(peaks, f) if f else r.get("rarest")
        r["recounted"] = {"on": e["on"], "source": e["source"], "reports": len(e["points"]), "was": was}
        changed = True
    if changed:
        tops = [x["rarest"]["level"] for x in st["rain"] if x.get("rarest")]
        st["rain_level"] = max(tops) if tops else st.get("rain_level")
        st["recounted"] = max((x.get("recounted") or {}).get("on") or "" for x in st["rain"])
    return changed


def storm_reports(st, r, recs):
    """A gauge's own reports for a storm: those kept while it was open (tips), else a recount's (RECOUNTS)."""
    if r.get("tips"):
        return r["tips"]
    e = recs.get((st["creek"], st["start"], r["key"])) if recs else None
    return e["points"] if e else None


def harmonize(st, freq, recs=None):
    """One way of counting rain windows in every storm record, open or closed (staff 2026-12-30, "I want everything
    consistent"): each window is the larger of the wettest clock hours and the wettest minutes from the gauge's own
    reports, never more than the storm total; the 2-hour window is added where it's missing; storm sizes and the rarest
    window are read again from them. A creek's separate peaks get the same count for the rain that led up to each.
    Values only ever go up to the minute-to-minute count, so running it again changes nothing. True if anything changed."""
    start, end, changed = parse_t(st["start"]), parse_t(st["end"]), False
    for r in st.get("rain") or []:
        f = freq.get(str(r.get("number"))) if freq else None
        hourly = {parse_t(h): v for h, v in r.get("series") or []}
        pts = storm_reports(st, r, recs)
        sl = sliding_peaks(pts, start, end) if pts else {}
        total = r.get("total") or 0
        peaks = dict(r.get("peaks") or {})
        for m in SUB_HOURLY + [str(h * 60) for h in PEAK_HOURS]:
            old = (peaks.get(m) or {}).get("in")
            v = old or 0
            if int(m) >= 60 and int(m) % 60 == 0:
                v = max(v, window_peak(hourly, start, end, int(m) // 60)[0])
            v = round(min(max(v, sl.get(m, 0)), total) if total else max(v, sl.get(m, 0)), 2)
            if old is None and v <= 0:
                continue
            new = {"in": v, "rate": rate(f, int(m), v)}
            if peaks.get(m) != new:
                peaks[m], changed = new, True
        run = 0.0   # a longer window holds at least what a shorter one inside it does
        for m in sorted(peaks, key=int):
            if peaks[m]["in"] < run - 1e-9:
                peaks[m], changed = {"in": round(run, 2), "rate": rate(f, int(m), round(run, 2))}, True
            run = max(run, peaks[m]["in"])
        r["peaks"] = dict(sorted(peaks.items(), key=lambda kv: int(kv[0])))
        rr = rarest_of(r["peaks"], f) if f else r.get("rarest")
        if rr != r.get("rarest"):
            r["rarest"], changed = rr, True
    main = next((x for x in st.get("rain") or [] if not x.get("support")), None)
    pts = storm_reports(st, main, recs) if main else None
    f = freq.get(str(main.get("number"))) if (freq and main) else None
    for lv in st.get("levels") or []:
        for p in lv.get("peaks") or []:
            b = p.get("rain")
            if not b or not pts:
                continue
            sl = sliding_peaks(pts, parse_t(b["from"]), parse_t(p["at"]), [60, 120, 180, 360])
            for m in ("60", "180", "360"):
                old = (b.get(m) or {}).get("in") or 0
                v = round(max(old, min(sl.get(m, 0), b.get("total") or sl.get(m, 0))), 2)
                new = {"in": v, "rate": rate(f, int(m), v)}
                if b.get(m) != new:
                    b[m], changed = new, True
    tops = [x["rarest"]["level"] for x in st.get("rain") or [] if x.get("rarest")]
    lvl = max(tops) if tops else st.get("rain_level")
    if lvl != st.get("rain_level"):
        st["rain_level"], changed = lvl, True
    return changed


def build_storm(c, start, end, ledger, S, freq, now, track, tlevels=None):
    rain_g, stage_g = creek_gauges(c)
    resp_end = min(end + dt.timedelta(hours=S["STORM_RESPONSE_HOURS"]), now.replace(minute=0, second=0))
    st = {"creek": c["id"], "name": c["name"], "start": hkey(start), "end": hkey(end),
          "hours": int((end - start).total_seconds() // 3600) + 1, "rain": [], "levels": [],
          "status": None, "quiet": sorted(track.get("quiet", [])), "rising_fast": bool(track.get("rising_fast"))}
    rank = track.get("status_rank")
    if rank is not None:
        st["status"] = [k for k, v in STATUS_RANK.items() if v == rank][0]
    peak_hour = None
    for g in rain_g:
        s = hours_of(ledger, g["key"])
        total = round(sum(v for h, v in s.items() if start <= h <= end), 2)
        f = freq.get(str(g.get("number"))) if freq else None
        peaks = {}
        sl = dict((track.get("slide") or {}).get(g["key"], {}))   # minute to minute, kept while the storm was open
        # no peak can hold more rain than the whole storm: once the storm's last wet hour is in the hourly record, the
        # kept peaks are held to the storm's total (clears peaks a storm took over from the one before it, Dec 30, 2026)
        cap = total if now >= end + dt.timedelta(hours=2) else None
        if cap is not None:
            sl = {m: min(v, cap) for m, v in sl.items() if v is not None}
        for m in SUB_HOURLY:   # sampled every run while the storm was open
            v = (track.get("sub") or {}).get(g["key"], {}).get(m)
            vals = [x for x in (v, sl.get(m)) if x is not None]; v = max(vals) if vals else None
            if v is not None and cap is not None:
                v = min(v, cap)
            if v is not None:
                peaks[m] = {"in": round(v, 2), "rate": rate(f, int(m), v)}
        for hrs in PEAK_HOURS:
            v, at = window_peak(s, start, end, hrs)
            v = round(max(v, sl.get(str(hrs * 60), 0)), 2)   # the wettest clock hours, or minute to minute if more
            peaks[str(hrs * 60)] = {"in": v, "rate": rate(f, hrs * 60, v)}
            if hrs == 1 and v > 0 and not g["support"] and (peak_hour is None or v > peak_hour[1]):
                peak_hour = (at, v)
        st["rain"].append({"key": g["key"], "label": g.get("label"), "number": g.get("number"), "support": g["support"],
                           "total": total, "peaks": peaks,
                           "rarest": rarest_of(peaks, f) if f else None,
                           "series": [[hkey(h), round(v, 2)] for h, v in sorted(s.items()) if start <= h <= end]})
        tips = (track.get("tips") or {}).get(g["key"])
        if tips:   # each report, for the storm record's cumulative rain graph (storms from Dec 30, 2026 on)
            st["rain"][-1]["tips"] = tips
            st["rain"][-1]["tips_from"] = (track.get("tips_from") or {}).get(g["key"])
    for g in stage_g:
        s = {h: v for h, v in hours_of(ledger, g["key"]).items() if start - dt.timedelta(hours=6) <= h <= resp_end}
        inside = {h: v for h, v in s.items() if start <= h <= resp_end}
        if not inside:
            st["levels"].append({"key": g["key"], "label": g.get("label"), "number": g.get("number"), "peak": None})
            continue
        ph = max(inside, key=lambda h: (inside[h], -h.timestamp()))
        lv = []
        for t in g.get("thresholds") or []:
            n = sum(1 for v in inside.values() if v >= t["value"])
            lv.append({"name": t["name"], "level": t.get("level"), "value": t["value"], "hours": n})
        reached = max([t["level"] or 0 for t in lv if t["hours"]] or [0])
        # the lag means something only when the creek rose after the heaviest rain
        base = s.get(start, min(inside.values()))
        lag = (ph - peak_hour[0]).total_seconds() / 3600 if peak_hour and peak_hour[0] else None
        if lag is not None and (lag < 0 or inside[ph] - base < 0.1):
            lag = None
        st["levels"].append({"key": g["key"], "label": g.get("label"), "number": g.get("number"), "tidal": bool(g.get("tidal")),
                             "start_value": s.get(start), "peak": inside[ph], "peak_at": hkey(ph), "reached": reached, "thresholds": lv,
                             "lag_hours": round(lag, 1) if lag is not None else None,
                             "series": [[hkey(h), v] for h, v in sorted(s.items())]})
        # more than one peak: each with its level and the rain that led up to it (from the low point before it)
        ser = sorted(inside.items())
        pk = creek_peaks(ser)
        if len(pk) >= 2:
            main_r = next((g2 for g2 in rain_g if not g2["support"]), rain_g[0] if rain_g else None)
            rs = hours_of(ledger, main_r["key"]) if main_r else {}
            f = freq.get(str(main_r.get("number"))) if freq and main_r else None
            out = []
            for i, it in pk:
                h, v = ser[i]
                frm = ser[it][0] if it < i else start
                frm = max(frm - dt.timedelta(hours=1), start)   # the hour the low came in can be wet already
                lvl = max([t.get("level") or 0 for t in g.get("thresholds") or [] if v >= t["value"]] or [0])
                burst = {"from": hkey(frm), "total": round(sum(x for t, x in rs.items() if frm <= t <= h), 2)}
                for hrs in (1, 3, 6):
                    x, _ = window_peak(rs, frm, h, hrs)
                    burst[str(hrs * 60)] = {"in": x, "rate": rate(f, hrs * 60, x)}
                out.append({"at": hkey(h), "ft": v, "reached": lvl, "rain": burst if main_r else None})
            st["levels"][-1]["peaks"] = out
    # the tide during the storm, and the creek's peak against it (the first level gauge with a peak)
    lp = next((x for x in st["levels"] if x.get("peak") is not None), None)
    st["tide"] = storm_tide(c, start, resp_end, ledger, tlevels or {}, parse_t(lp["peak_at"]) if lp else None)
    for x in st["levels"]:   # each separate peak gets the tide at that hour too
        for p in x.get("peaks") or []:
            p["tide"] = peak_tide(c, ledger, parse_t(p["at"]), tlevels or {})
    if c["id"] in SFO_CREEKS:
        st["sfo"] = sfo_for(start, end, ledger)
    main = [r for r in st["rain"] if not r["support"]] or st["rain"]
    st["total"] = max([r["total"] for r in main] or [0])
    tops = [r["rarest"]["level"] for r in st["rain"] if r["rarest"]]
    st["rain_level"] = max(tops) if tops else (0 if any(freq.get(str(r["number"])) for r in st["rain"]) else None)
    st["reached"] = max([x.get("reached") or 0 for x in st["levels"]] or [0])
    return st


# --------------------------------------------------------------------------------------------- the season
def season_summary(c, days, storms, wy0):
    rain_g, stage_g = creek_gauges(c)
    mine = [s for s in storms if s["creek"] == c["id"]]
    out = {"creek": c["id"], "name": c["name"], "storms": len(mine), "rain": [], "levels": [], "status_days": {},
           "watch": sum(1 for s in mine if s.get("reached", 0) >= 2), "warning": sum(1 for s in mine if s.get("reached", 0) >= 3),
           # storms with the Bay (or ocean) above the average high tide, and the highest water in any storm
           "tide_station": tide_station(c),
           "tide_above_mhhw": sum(1 for s in mine if ((s.get("tide") or {}).get("above_mhhw") or -1) > 0),
           "tide_peak": max([(s.get("tide") or {}).get("peak") for s in mine if (s.get("tide") or {}).get("peak") is not None] or [None],
                            key=lambda v: -1e9 if v is None else v)}
    for g in rain_g:
        d = days.get("rain", {}).get(g["key"], {})
        rep = days.get("report", {}).get(g["key"], {})
        runs, fresh = sum(v[1] for v in rep.values()), sum(v[0] for v in rep.values())
        sa = (days.get("set_aside") or {}).get(g["key"])
        out["rain"].append({"key": g["key"], "label": g.get("label"), "support": g["support"], "total": round(sum(d.values()), 2),
                            "wet_days": sum(1 for v in d.values() if v >= 0.01), "reporting": round(fresh / runs, 3) if runs else None,
                            # readings set aside (gauge out of service): the season total stops the day before
                            "out_of_service": {"since": sa.get("since"), "note": sa.get("note"), "set_aside_in": round(sum(sa["read"].values()), 2)} if sa else None})
    for g in stage_g:
        d = days.get("level", {}).get(g["key"], {})
        rep = days.get("report", {}).get(g["key"], {})
        runs, fresh = sum(v[1] for v in rep.values()), sum(v[0] for v in rep.values())
        top = max(d.items(), key=lambda kv: kv[1]) if d else None
        th = g.get("thresholds") or []
        # the season's highest reading (any day, storm or not) and the flood level it reached; hours at each flood level
        # and the storm peaks, added up over this season's storms
        at = max([t.get("level") or 0 for t in th if top and top[1] >= t["value"]] or [0])
        hrs, peaks = {}, []
        for st in mine:
            for x in st.get("levels", []):
                if x["key"] != g["key"] or x.get("peak") is None:
                    continue
                peaks.append(x["peak"])
                for t in x.get("thresholds", []):
                    hrs[t["name"]] = hrs.get(t["name"], 0) + t["hours"]
        out["levels"].append({"key": g["key"], "label": g.get("label"), "max": top[1] if top else None, "max_day": top[0] if top else None,
                              "max_reached": at, "tidal": bool(g.get("tidal")),
                              "thresholds": [{"name": t["name"], "level": t.get("level"), "value": t["value"], "storm_hours": hrs.get(t["name"], 0)} for t in th],
                              "storm_peak_median": sorted(peaks)[len(peaks) // 2] if peaks else None,
                              "reporting": round(fresh / runs, 3) if runs else None})
    sd = days.get("status", {}).get(c["id"], {})
    for k, v in STATUS_RANK.items():
        out["status_days"][k] = sum(1 for x in sd.values() if x == v)
    if mine:
        big = max(mine, key=lambda s: ((s.get("rain_level") or 0), s.get("total") or 0))
        out["biggest"] = {"start": big["start"], "total": big["total"], "rain_level": big.get("rain_level"), "reached": big.get("reached")}
    return out


# --------------------------------------------------------------------------------------------- gauges set aside
def load_outages(path=os.path.join(LOOKUPS, "gauge_outages.csv"), gauges=os.path.join(LOOKUPS, "creek_gauges.csv")):
    """Gauges staff marked out of service (lookups/gauge_outages.csv), with their OneRain site number from creek_gauges.csv:
    {key: {"since": "YYYY-MM-DD", "note", "number"}}. fetch_onerain.py stops publishing them; here their readings from
    out_since on are set aside in the record (staff, 2026-11-26: San Bruno Mountain reading low, field verified)."""
    out, nums = {}, {}
    try:
        with open(gauges, newline="", encoding="utf-8-sig") as f:
            nums = {r["gauge"].strip(): (r.get("onerain_number") or "").strip() for r in csv.DictReader(f) if r.get("gauge")}
        with open(path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                k = (r.get("gauge") or "").strip()
                if k and not k.startswith("#"):
                    out[k] = {"since": (r.get("out_since") or "").strip()[:10], "note": (r.get("note") or "").strip(), "number": nums.get(k, "")}
    except FileNotFoundError:
        pass
    return out


def outage_for(key, number, outages):
    """The outage that covers a gauge: by its key, or by the same OneRain site under an older key (San Bruno Mountain
    was rain_mountain for San Bruno Creek until 2026-11-17)."""
    if key in outages:
        return outages[key]
    return next((o for o in outages.values() if number and str(o.get("number")) == str(number)), None)


def set_aside(out, outages, storms):
    """Readings of out-of-service gauges from out_since on: taken out of the hourly record and the day totals (kept in
    days["set_aside"] as they were read), and marked in each storm's rain list ("out_of_service"), where they no longer
    count toward the storm's total or rain level. Earlier readings stay as they are."""
    if not outages:
        return
    keys = {}
    for s in storms:
        for r in s.get("rain") or []:
            o = outage_for(r["key"], r.get("number"), outages)
            if o:
                keys[r["key"]] = o
    for k, o in outages.items():
        keys.setdefault(k, o)
    for k, o in keys.items():
        since = o.get("since") or "0000"
        rec = out["ledger"].get(k)
        if rec:
            rec["h"] = {h: v for h, v in rec["h"].items() if h[:10] < since}
        d = (out["days"].get("rain") or {}).get(k)
        if d is not None:
            moved = {x: v for x, v in d.items() if x >= since}
            if moved:
                sa = out["days"].setdefault("set_aside", {}).setdefault(k, {"read": {}})
                sa["read"].update(moved)
            if k in out["days"].get("set_aside", {}):
                out["days"]["set_aside"][k].update(since=o.get("since"), note=o.get("note"))
            for x in moved:
                del d[x]
    for s in storms:
        hit = False
        for r in s.get("rain") or []:
            o = keys.get(r["key"])
            if o and s["end"][:10] >= (o.get("since") or "0000"):
                r["out_of_service"] = {"since": o.get("since"), "note": o.get("note")}
                hit = True
        if hit:
            use = [r for r in s["rain"] if not r.get("out_of_service")]
            main = [r for r in use if not r["support"]] or use
            s["total"] = max([r["total"] for r in main] or [0])
            tops = [r["rarest"]["level"] for r in use if r.get("rarest")]
            s["rain_level"] = max(tops) if tops else (0 if s.get("rain_level") is not None else None)


def update_days(days, ledger, creeks, sensors, now):
    """Day totals for the water year, redone from the hourly record for the days it covers; older days are kept."""
    covered = {}
    for key, rec in ledger.items():
        for k, v in rec["h"].items():
            covered.setdefault(key, {}).setdefault(k[:10], []).append(v)
    first = (now - dt.timedelta(days=KEEP_DAYS - 1)).strftime("%Y-%m-%d")   # the oldest record day may be partial
    for key, by_day in covered.items():
        kind = ledger[key]["kind"]
        if kind in ("tidepred", "wind"):
            continue
        tgt = days.setdefault("rain" if kind == "rain" else "tide" if kind == "tide" else "level", {}).setdefault(key, {})
        for d, vals in by_day.items():
            if d >= first:
                tgt[d] = round(sum(vals), 2) if kind == "rain" else max(vals)
    today = now.strftime("%Y-%m-%d")
    for key, e in sensors.items():   # how often each gauge was reporting (each run counts once)
        r = days.setdefault("report", {}).setdefault(key, {}).setdefault(today, [0, 0])
        r[1] += 1
        sig = e.get("signals") or {}
        if (sig.get("fresh") if "fresh" in sig else bool(sig.get("trend"))) and not e.get("error"):
            r[0] += 1
    for c in creeks:
        k = (c.get("status") or {}).get("key")
        if k in STATUS_RANK:
            sd = days.setdefault("status", {}).setdefault(c["id"], {})
            sd[today] = max(sd.get(today, 0), STATUS_RANK[k])
    return days


def run(creeks_json, previous, now, S=None, freq=None, tide_tracker=None, fetch=None, tides=True, outages=None):
    S = S or load_settings()
    outages = load_outages() if outages is None else outages
    if freq is None:
        freq, _ = load_rain_frequency()
        freq = freq or {}
    wy0 = water_year_start(now.date())
    prev = previous or {}
    out = {"generated": now.strftime("%Y-%m-%d %H:%M"), "water_year": wy_label(wy0), "wy_start": wy0.isoformat(),
           "rules": {k: S[k] for k in SETTINGS}, "ledger": prev.get("ledger", {}), "days": prev.get("days", {}),
           "storms": prev.get("storms", []), "track": prev.get("track", {}), "previous": prev.get("previous"),
           # the first day this record covers (creeks.json reaches back about two days when it starts); the archive's
           # history can fill in earlier days later in the same format
           "since": prev.get("since") or max(wy0, (now - dt.timedelta(hours=48)).date()).isoformat(),
           "tide_fetched": prev.get("tide_fetched")}
    if prev.get("water_year") and prev["water_year"] != out["water_year"]:   # a new water year: last season is kept as "previous"
        out["previous"] = {"water_year": prev["water_year"], "summary": prev.get("summary"), "storms": prev.get("storms", [])}
        out["days"], out["storms"] = {}, [s for s in prev.get("storms", []) if s["end"] >= hkey(dt.datetime.combine(wy0, dt.time()))]
        out["since"] = wy0.isoformat()
    sensors = creeks_json.get("sensors") or {}
    creeks = (creeks_json.get("creeks") or []) + (creeks_json.get("creeks_preview") or [])
    merge_ledger(out["ledger"], sensors, now)
    out["sfo_fetched"] = prev.get("sfo_fetched")
    out["sfo_cli"] = {d: v for d, v in (prev.get("sfo_cli") or {}).items() if d >= wy0.isoformat()}
    out["sfo_cli_final"] = [d for d in prev.get("sfo_cli_final", []) if d >= wy0.isoformat()]
    if tides:
        out["tide_problems"] = update_tides(out, {tide_station(c) for c in creeks}, now, fetch) or prev.get("tide_problems") or []
        update_sfo(out, now, fetch)
    tlev = tide_levels(tide_tracker)
    update_days(out["days"], out["ledger"], creeks, sensors, now)
    set_aside(out, outages, out["storms"])   # out-of-service gauges: before storms are found, so they don't make one
    out["storms"] = drop_repeats(out["storms"])   # repeats written before 2026-11-25 are taken out
    recs = load_recounts()
    for st in out["storms"]:   # closed storms with a recount in lookups/storm_recounts.csv (once each)
        recount_storm(st, recs, freq)
    done = {(s["creek"], s["start"]) for s in out["storms"]}
    closed_at = {}
    for s in out["storms"]:
        closed_at.setdefault(s["creek"], []).append((s["start"], s["end"]))
    track, opened = out["track"], []
    hold = dt.timedelta(hours=S["STORM_DRY_HOURS"] + S["STORM_RESPONSE_HOURS"])
    for c in creeks:
        rain_g, stage_g = creek_gauges(c)
        series = [hours_of(out["ledger"], g["key"]) for g in rain_g]
        for start, end in find_storms(series, S):
            if (c["id"], hkey(start)) in done:
                continue
            if any(a <= hkey(end) and hkey(start) <= b for a, b in closed_at.get(c["id"], [])):
                continue   # the rest of a storm already written, its first hours gone from the hourly record
            total = max([round(sum(v for h, v in s.items() if start <= h <= end), 2) for s in series] or [0])
            if total < S["STORM_MIN_IN"] - 1e-9:
                continue
            # what this run sees for the storm (kept between runs while it is open): the 15- and 30-minute peaks,
            # rising fast, the creek's highest status and gauges that went quiet
            # this storm's own record first; else one that overlaps it. Strictly after start - STORM_DRY_HOURS: a storm that
            # ended right at that line is the storm before (a new storm 6 dry hours after one kept the first one's peaks,
            # San Bruno, Dec 30, 2026)
            tk = track.get(c["id"] + "|" + hkey(start))
            if tk is None:
                tk = next((v for k, v in track.items() if v.get("creek") == c["id"] and v.get("start", "") <= hkey(end)
                           and v.get("end", "") > hkey(start - dt.timedelta(hours=S["STORM_DRY_HOURS"]))), None)
            tk = dict(tk or {}, creek=c["id"])
            if now - end < hold + dt.timedelta(hours=1):   # still open: sample this run
                for g in rain_g:
                    tot = ((sensors.get(g["key"]) or {}).get("signals") or {}).get("totals") or {}
                    sub = tk.setdefault("sub", {}).setdefault(g["key"], {})
                    for m in SUB_HOURLY:
                        if tot.get(m) is not None:
                            sub[m] = max(sub.get(m, 0), tot[m])
                    sl = tk.setdefault("slide", {}).setdefault(g["key"], {})
                    for m, v in sliding_peaks((sensors.get(g["key"]) or {}).get("points"), start, end).items():
                        sl[m] = max(sl.get(m, 0), v)
                    tips = tk.setdefault("tips", {})
                    gp = (sensors.get(g["key"]) or {}).get("points") or []
                    tips[g["key"]] = merge_tips(tips.get(g["key"]), gp, start, end)
                    if gp:   # from when the reports are complete (the earliest reading any run saw); before it, the hourly record
                        tf = tk.setdefault("tips_from", {})
                        tf[g["key"]] = min([x for x in (tf.get(g["key"]), min(p[0] for p in gp if p and p[0])) if x])
                for g in rain_g + stage_g:
                    sig = (sensors.get(g["key"]) or {}).get("signals") or {}
                    if sig.get("rising_fast"):
                        tk["rising_fast"] = True
                    if "fresh" in sig and not sig["fresh"]:
                        tk["quiet"] = sorted(set(tk.get("quiet", [])) | {g.get("label") or g["key"]})
                k = (c.get("status") or {}).get("key")
                if k in STATUS_RANK:
                    tk["status_rank"] = max(tk.get("status_rank", 0), STATUS_RANK[k])
            tk["start"], tk["end"] = hkey(start), hkey(end)
            st = build_storm(c, start, end, out["ledger"], S, freq, now, tk, tlev)
            if now - end >= hold:   # closed: written once, kept as it is
                st["closed"] = now.strftime("%Y-%m-%d %H:%M")
                out["storms"].append(st)
                done.add((c["id"], st["start"]))
            else:
                opened.append(st)
                track["%s|%s" % (c["id"], hkey(start))] = tk
    # tracking for storms that are still open only
    keep = {"%s|%s" % (s["creek"], s["start"]) for s in opened}
    out["track"] = {k: v for k, v in track.items() if k in keep}
    out["open"] = opened
    # storms closed before the tide was recorded: add their tide once, when the hourly tide record covers them (the first
    # NOAA read goes back 5 days). Only the "tide" field is added; the rest of a closed storm stays as it was.
    byid = {c["id"]: c for c in creeks}
    for st in out["storms"]:
        c = byid.get(st["creek"])
        if (st.get("tide") or {}).get("peak") is not None or not c:
            continue
        stn = tide_station(c)
        have = hours_of(out["ledger"], "tide:" + stn)
        s0 = parse_t(st["start"])
        if not have or min(have) > s0:
            continue
        lp = next((x for x in st.get("levels") or [] if x.get("peak") is not None), None)
        r_end = parse_t(st["end"]) + dt.timedelta(hours=S["STORM_RESPONSE_HOURS"])
        td = storm_tide(c, s0, r_end, out["ledger"], tlev, parse_t(lp["peak_at"]) if lp else None)
        if td.get("peak") is not None:
            td["added_later"] = True
        st["tide"] = td
    sfo_h = hours_of(out["ledger"], "sfo:" + SFO_STATION)
    for st in out["storms"]:   # closed San Bruno storms from before SFO was recorded: added once, when the record covers them
        if st["creek"] in SFO_CREEKS and not st.get("sfo") and out.get("sfo_fetched") and sfo_h is not None:
            s0, e0 = parse_t(st["start"]), parse_t(st["end"])
            if now - s0 <= dt.timedelta(days=6):
                st["sfo"] = dict(sfo_for(s0, e0, out["ledger"]) or {}, added_later=True) if out["ledger"].get("sfo:" + SFO_STATION) else None
    for st in out["storms"] + opened:   # every storm counted the same way (2026-12-30)
        harmonize(st, freq, recs)
    set_aside(out, outages, out["storms"] + opened)
    out["storms"].sort(key=lambda s: (s["start"], s["creek"]))
    out["summary"] = [season_summary(c, out["days"], out["storms"] + opened, wy0) for c in creeks]
    out["creeks"] = [{"id": c["id"], "name": c["name"], "short": c.get("short"), "preview_only": bool(c.get("preview_only")),
                      "status": (c.get("status") or {}).get("key")} for c in creeks]
    return out


def main():
    args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] != "--tide-tracker"]
    creeks_path, out_path = args[0], args[1]
    with open(creeks_path) as f:
        cj = json.load(f)
    try:
        with open(out_path) as f:
            previous = json.load(f)
    except (OSError, ValueError):
        previous = {}
    gen = cj.get("generated")
    now = parse_t(gen) if gen else dt.datetime.now()
    tt = None
    if "--tide-tracker" in sys.argv:
        try:
            with open(sys.argv[sys.argv.index("--tide-tracker") + 1]) as f:
                tt = json.load(f)
        except (OSError, ValueError, IndexError):
            tt = None
    out = run(cj, previous, now, tide_tracker=tt, tides="--no-tides" not in sys.argv)
    with open(out_path, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print("Storm tracker %s: %d storms closed, %d open; %d gauges in the hourly record" %
          (out["water_year"], len(out["storms"]), len(out["open"]), len(out["ledger"])))
    for s in out["open"]:
        t = s.get("tide") or {}
        print("  open: %s from %s, %.2f in so far; %s highest water %s ft NAVD88%s" % (s["name"], s["start"], s["total"], t.get("name"),
              t.get("peak"), "" if t.get("push_max") is None else ", up to %+.2f ft above the tide table" % t["push_max"]))


if __name__ == "__main__":
    main()
