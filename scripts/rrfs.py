"""RRFS rain forecast for each creek, from AQPI / CW3E (staff view only; staff, 2026-11-20).

AQPI (Advanced Quantitative Precipitation Information, run by CW3E at UC San Diego) posts the RRFS model's rain
forecast (QPF) for San Mateo County every hour on its datashare, as two CSV files:
  qpf01rrfs/SMCEM_qpf01rrfs.csv        rain in each hour, out to about 3.5 days (the 84-hour run, every 6 hours)
  qpf15minrrfs/SMCEM_qpf15minrrfs.csv  rain in each 15 minutes, out to about 18 hours (the hourly run)
One row per model grid point (3 km apart) with its watershed name, POINT (lon lat) and run time (UTC); then one
column per step, qpf01rrfs_YYYYMMDDHHMM = the rain in the hour (or 15 minutes) ENDING at that UTC time.
Units are not stated in the files. They are inches: on 2026-11-20 the 6 AM run gave about 0.2 in near San Bruno for
4-10 AM, against 0.12 in from the NWS forecast and 0.08-0.32 in measured (in mm it would be 0.01 in). AQPI to confirm.

For each creek this step averages the grid points inside its County watershed (the `watershed` column of
lookups/forecast_points.csv, polygons in data/watersheds.geojson). A watershed with fewer than MIN_POINTS grid points
inside also takes the nearest points to its forecast point. It keeps the average and the wettest point per step, the
totals for the next 6, 24 and 72 hours, the wettest hour and 15 minutes, a rough storm size against NOAA Atlas 14
at the creek's main rain gauge (as for the NWS forecast; the size is only as good as the forecast), and the stretches
where the watershed average reaches Heavy (1-year storm) or more over any window from 15 minutes to 6 hours ("heavy";
the Creeks page shades them). The wettest grid point is kept but never rated: it crosses the line far more often.

It never changes a creek's status, and the pages show it only in the staff view (?preview=1), never on the kiosks.

Each file is saved as downloaded (rrfs_raw_60.csv, rrfs_raw_15.csv, kept on the data branch). A download that fails is
tried once more; if it still fails, the saved copy is used (under 30 hours old), so the staff page keeps every graph.
While the saved run is still the newest one CW3E would have posted (STALE), that's only a note in the file ("notes");
after that it's listed in "problems", which the Rain Forecast page shows (staff, 2026-12-11).

The longer outlook (staff, 2026-12-17): AQPI also posts a 6-hour rain forecast out to about 11 days as three
ensemble percentiles, qpf06p10 / qpf06p50 / qpf06p90 (SMCEM_qpf06pNN.csv, same layout, its own grid). Each creek's
watershed (and each ungauged watershed with a graph) gets the watershed average of each ("e6": p10, p50, p90 per
6-hour step) for the Rain Forecast page's "Next 11 days" graphs: the middle forecast as bars, the 10th-90th as a range.
A percentile at each step is not a storm total: adding up the p90 steps overstates the high case. The files are fetched
only when the saved run is ENSEMBLE_EVERY old (new runs come about every 6 hours) and saved as rrfs_raw_e6pNN.csv.

Each new 11-day outlook run goes in rrfs_e6_log.csv (run, area, 6-hour step, p10/p50/p90), kept as long.
Every new run is also added to rrfs_log.csv (run, product, creek, step, inches; steps with rain only), kept for
LOG_DAYS, so the forecasts can be checked against the gauges after a storm.

Usage: python rrfs.py OUTPUT.json --creeks out/creeks.json [--min-age MINUTES]
"""

import csv
import datetime as dt
import io
import json
import math
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
BASE = "https://cw3e-datashare.ucsd.edu/AQPI/"
PRODUCTS = {"60": "qpf01rrfs/SMCEM_qpf01rrfs.csv", "15": "qpf15minrrfs/SMCEM_qpf15minrrfs.csv"}
UA = "OneShoreline-FEWS/1.0 (https://github.com/OneShorelineSMC/oneshorelinefews)"
MIN_POINTS = 2
LOG_DAYS = 60
UTC = dt.timezone.utc
SIZE_MIN = (15, 30, 60, 180, 360, 1440)   # windows rated against Atlas 14 (15-60 min from the 15-minute product)


# the forecast names on the staff page; how old a run can be before CW3E's next one should be out (hourly product:
# a run every 6 hours, posted a few hours after its start; 15-minute product: every hour)
ENSEMBLE = {"p10": "qpf06p10/SMCEM_qpf06p10.csv", "p50": "qpf06p50/SMCEM_qpf06p50.csv", "p90": "qpf06p90/SMCEM_qpf06p90.csv"}
ENSEMBLE_EVERY = dt.timedelta(hours=5)    # fetch again once the saved run is this old
ENSEMBLE_STALE = dt.timedelta(hours=36)   # older than this: not shown
LABEL = {"60": "The hourly forecast (qpf01rrfs)", "15": "The 15-minute forecast (qpf15minrrfs)"}
STALE = {"60": dt.timedelta(hours=10), "15": dt.timedelta(hours=4)}


def fetch_retry(fetch, url):
    """One more try if the first download fails (a timeout is usually a slow moment at the datashare)."""
    try:
        return fetch(url)
    except Exception:  # noqa: BLE001
        return fetch(url)


def get(url, timeout=60):   # two tries of each file: at most 4 minutes in the 6-minute step
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8-sig")


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%MZ")


def parse_iso(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC)


def parse_csv(text):
    """(run_time, [step end times], [(name, lon, lat, [inches or None])])."""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError("empty file")
    head = [h.strip() for h in rows[0]]
    try:
        i_name, i_pt, i_run = head.index("name"), head.index("gridpoint"), head.index("run_time")
    except ValueError:
        raise ValueError("columns name, gridpoint, run_time not found")
    cols = [(i, h) for i, h in enumerate(head) if "_" in h and h.rsplit("_", 1)[1].isdigit() and len(h.rsplit("_", 1)[1]) == 12]
    if not cols:
        raise ValueError("no forecast columns")
    steps = [dt.datetime.strptime(h.rsplit("_", 1)[1], "%Y%m%d%H%M").replace(tzinfo=UTC) for _, h in cols]
    run, pts = None, []
    for r in rows[1:]:
        if len(r) <= i_run:
            continue
        p = r[i_pt].strip()
        if not p.upper().startswith("POINT"):
            continue
        try:
            lon, lat = (float(x) for x in p[p.index("(") + 1:p.index(")")].split())
        except ValueError:
            continue
        run = run or r[i_run].strip()
        vals = []
        for i, _ in cols:
            try:
                v = float(r[i])
                vals.append(v if math.isfinite(v) and 0 <= v < 20 else None)
            except (ValueError, IndexError):
                vals.append(None)
        pts.append((r[i_name].strip(), lon, lat, vals))
    if not pts:
        raise ValueError("no grid points")
    run_t = dt.datetime.strptime(run, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
    return run_t, steps, pts


# ---------------------------------------------------------------- watersheds

def _in_ring(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def in_shape(x, y, geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        if poly and _in_ring(x, y, poly[0]) and not any(_in_ring(x, y, h) for h in poly[1:]):
            return True
    return False


def load_watersheds(path=os.path.join(ROOT, "data", "watersheds.geojson")):
    with open(path) as f:
        gj = json.load(f)
    out = {}
    for ft in gj.get("features", []):
        n = ((ft.get("properties") or {}).get("name") or "").strip().upper()
        if n and ft.get("geometry"):
            out.setdefault(n, []).append(ft["geometry"])
    return out


def load_points(path=os.path.join(ROOT, "lookups", "forecast_points.csv")):
    """{creek: {"lat", "lon", "watersheds": [NAME, ...]}} from forecast_points.csv."""
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            cid = (r.get("creek") or "").strip()
            if not cid:
                continue
            try:
                lat, lon = float(r["lat"]), float(r["lon"])
            except (TypeError, ValueError, KeyError):
                continue
            ws = [w.strip().upper() for w in (r.get("watershed") or "").split(";") if w.strip()]
            out[cid] = {"lat": lat, "lon": lon, "watersheds": ws}
    return out


def km(lat1, lon1, lat2, lon2):
    x = (lon2 - lon1) * math.cos(math.radians((lat1 + lat2) / 2)) * 111.32
    return math.hypot(x, (lat2 - lat1) * 110.57)


def assign(grid, points, sheds, min_points=MIN_POINTS):
    """{creek: {"idx": [grid row numbers], "how": "inside" | "inside+nearest" | "nearest", "inside": n}}."""
    # AQPI's file lists a grid point once for each of its own watersheds the point falls in, so many points come two or
    # three times (526 rows, 304 points on 2026-11-30). Each point counts once, or the average leans toward the
    # border points (staff, 2026-11-30).
    seen, first = set(), []
    for i, (_, lon, lat, _) in enumerate(grid):
        if (round(lon, 4), round(lat, 4)) not in seen:
            seen.add((round(lon, 4), round(lat, 4)))
            first.append(i)
    out = {}
    for cid, p in points.items():
        geoms = [g for w in p["watersheds"] for g in sheds.get(w, [])]
        inside = [i for i in first if any(in_shape(grid[i][1], grid[i][2], g) for g in geoms)]
        idx = list(inside)
        if len(idx) < min_points:
            near = sorted((km(p["lat"], p["lon"], grid[i][2], grid[i][1]), i) for i in first if i not in idx)
            idx += [i for _, i in near[:min_points - len(idx)]]
        out[cid] = {"idx": idx, "inside": len(inside),
                    "how": "inside" if len(inside) >= min_points else ("inside+nearest" if inside else "nearest")}
    return out


# ---------------------------------------------------------------- per creek

def series(grid, idx, n):
    """Average and wettest point per step (None where no point has a value)."""
    avg, mx = [], []
    for k in range(n):
        v = [grid[i][3][k] for i in idx if grid[i][3][k] is not None]
        avg.append(round(sum(v) / len(v), 3) if v else None)
        mx.append(round(max(v), 3) if v else None)
    return avg, mx


def window_max(steps, vals, step_min, minutes, now):
    """Wettest total over any `minutes` window of whole steps ending after now: (inches, end time) or None."""
    k = max(1, minutes // step_min)
    best = None
    for j in range(len(steps)):
        if steps[j] <= now:
            continue
        a = j - k + 1
        if a < 0:
            continue
        span = steps[a:j + 1]
        if (span[-1] - span[0]) != dt.timedelta(minutes=step_min * (k - 1)):
            continue   # a gap in the steps (some hours are missing from the files)
        v = vals[a:j + 1]
        if any(x is None for x in v):
            continue
        s = sum(v)
        if best is None or s > best[0]:
            best = (s, steps[j])
    return best


def total(steps, vals, a, b):
    return sum(v for t, v in zip(steps, vals) if v is not None and a < t <= b)


LEVEL_YEARS = ((5, 3), (2, 2), (1, 1))   # Intense = 5-year storm, Very heavy = 2-year, Heavy = 1-year (as the gauges)
SHADE_MIN = (15, 30, 60, 180, 360)       # shaded windows: up to 6 hours (a 24-hour window would shade a whole day)


def heavy_spans(series_by_step, by_min, years_fn, now, max_min=None):
    """Stretches where the forecast reaches Heavy or more at the creek's main rain gauge (NOAA Atlas 14), over any window of
    SHADE_MIN: [{"start", "end", "level", "minutes", "in", "years", "win_start", "win_end"}], merged where they overlap, the
    strongest window kept (win_start / win_end: its hours; start / end: the whole stretch).
    series_by_step: {step_min: (steps, values)}; windows up to 60 min use the 15-minute product, longer ones the hourly."""
    hits = []
    q_end = series_by_step[15][0][-1] if series_by_step.get(15) and series_by_step[15][0] else None
    for m in SHADE_MIN:
        for sm in (15, 60):
            if (max_min and m > max_min) or sm not in series_by_step or m not in by_min or m % sm or (sm == 15 and m > 60):
                continue
            steps, vals = series_by_step[sm]
            table, k = by_min[m], max(1, m // sm)
            for j in range(k - 1, len(steps)):
                if steps[j] <= now or (sm == 60 and m <= 60 and q_end and steps[j] <= q_end):
                    continue   # up to an hour: the 15-minute product where it reaches, the hourly one after it
                span, v = steps[j - k + 1:j + 1], vals[j - k + 1:j + 1]
                if span[-1] - span[0] != dt.timedelta(minutes=sm * (k - 1)) or any(x is None for x in v):
                    continue
                y = years_fn(table, sum(v))
                if not y:
                    continue
                lvl = next(l for yy, l in LEVEL_YEARS if y >= yy) if y >= 1 else 0
                if lvl:   # shade the wet part of the window only (a 6-hour window may be mostly dry around a burst)
                    wet = [i for i, x in enumerate(v) if x >= 0.01]
                    a0, a1 = (wet[0], wet[-1]) if wet else (0, len(v) - 1)
                    w0, w1 = span[a0] - dt.timedelta(minutes=sm), span[a1]
                    hits.append([w0, w1, lvl, m, round(sum(v), 2), y, w0, w1])
    hits.sort()
    out = []
    for h in hits:
        if out and h[0] <= out[-1][1]:
            o = out[-1]
            o[1] = max(o[1], h[1])
            if (h[2], h[5]) > (o[2], o[5]):
                o[2:] = h[2:]
        else:
            out.append(list(h))
    # win_start / win_end: the strongest window's own (wet) hours, for its amount and rating (staff 2026-12-29: pages printed
    # "Intense 3:00-11:00 PM: 1.01 in in 1 hr" for the whole stretch when the 1.01 in fell 7:45-8:45 PM)
    return [{"start": iso(a), "end": iso(b), "level": l, "minutes": m, "in": d, "years": y, "win_start": iso(wa), "win_end": iso(wb)}
            for a, b, l, m, d, y, wa, wb in out]


def storm_size(windows, by_min, years_fn, max_min=None):
    """Rarest of the rated windows: {"minutes", "in", "years", "end", "one_year_in"}; None without Atlas 14."""
    best = None
    for m, w in windows.items():
        table = by_min.get(m)
        if not table or not w or w[0] <= 0 or (max_min and m > max_min):
            continue
        one = table[min(table)]
        y = years_fn(table, w[0])
        key = (y or 0, w[0] / one)
        if best is None or key > best[0]:
            best = (key, {"minutes": m, "in": round(w[0], 2), "years": y, "end": iso(w[1]), "one_year_in": round(one, 2)})
    return best[1] if best else None


def creek_freq(c, sensors):
    sys.path.insert(0, HERE)
    from nws_forecast import main_rain_gauge
    g = main_rain_gauge(c)
    freq = ((sensors.get(g["key"]) or {}).get("signals") or {}).get("freq") if g else None
    if not freq:
        return None, g
    return {int(m): {float(a): d for a, d in v.items()} for m, v in (freq.get("minutes") or {}).items()}, g


def hourly_best(products, by_step):
    """One hourly series from the newest forecast (staff, 2026-12-03: an orange rating from the 4 AM 15-minute run sat
    beside 6 / 24 / 72-hour totals from the 10 PM hourly run, which had no burst). When the 15-minute run is newer than
    the hourly one, its whole hours are used as far as it reaches, and the hourly run's hours after that.
    Returns (steps, values, made_of) where made_of says which runs were used."""
    h = by_step.get(60)
    q = by_step.get(15)
    if not q or "15" not in products or ("60" in products and products["15"][0] <= products["60"][0]):
        return (h[0], h[1], "hourly") if h else (None, None, None)
    q_steps, q_vals = q
    hours, vals = [], []
    for j, t in enumerate(q_steps):
        if t.minute != 0 or j < 3:
            continue
        span, v = q_steps[j - 3:j + 1], q_vals[j - 3:j + 1]
        if span[-1] - span[0] != dt.timedelta(minutes=45) or any(x is None for x in v):
            continue
        hours.append(t)
        vals.append(round(sum(v), 3))
    if not hours:
        return (h[0], h[1], "hourly") if h else (None, None, None)
    if h:
        for t, v in zip(*h):
            if t > hours[-1]:
                hours.append(t)
                vals.append(v)
    return hours, vals, "15+60" if h else "15"


def forecast_area(e, products, point, sheds, now):
    """Fills e with one area's forecast (a creek's watershed, or an ungauged watershed): per product the average and the
    wettest grid point per step and the points used ("p60" / "p15"), the wettest hour and 15 minutes, and the totals for
    the next 6, 24 and 72 hours. Returns (windows, by_step) for the ratings."""
    windows, by_step = {}, {}
    for key, (run, steps, grid) in products.items():
        a = assign(grid, {"x": point}, sheds)["x"]
        avg, mx = series(grid, a["idx"], len(steps))
        sm = int(key)
        e["p" + key] = {"avg": avg, "max": mx, "points": len(a["idx"]), "how": a["how"],
                        "pts": [[round(grid[i][1], 4), round(grid[i][2], 4)] for i in a["idx"]]}   # lon, lat (RainForecast.html map)
        by_step[sm] = (steps, avg)
        for m in SIZE_MIN:
            if (sm == 15 and m <= 60) or (sm == 60 and m > 60):
                windows[m] = window_max(steps, avg, sm, m, now)
        pk = window_max(steps, avg, sm, sm, now)
        if pk:
            e["peak" + key] = {"in": round(pk[0], 2), "end": iso(pk[1])}
    # totals, the wettest hour and the 3- and 6-hour ratings from the newest run (hourly_best); the hourly graph keeps
    # the hourly run as it is
    hs, hv, made = hourly_best(products, by_step)
    if hs:
        e["totals"] = {str(h): round(total(hs, hv, now, now + dt.timedelta(hours=h)), 2) for h in (6, 24, 72)}
        e["totals_from"] = made
        pk = window_max(hs, hv, 60, 60, now)
        if pk:
            e["peak60"] = {"in": round(pk[0], 2), "end": iso(pk[1])}
        for m in SIZE_MIN:
            if m > 60:
                windows[m] = window_max(hs, hv, 60, m, now)
        by_step = dict(by_step)
        by_step[60] = (hs, hv)
    return windows, by_step


# ---------------------------------------------------------------- watersheds without a creek gauge (staff, 2026-11-20)
# The County watersheds of 0.5 sq mi or more that no FEWS creek covers (lookups/ungauged_watersheds.csv, from the
# white paper "Ungauged creeks: rain-only status?", Oct 2026). Forecast only: there is nothing measured in most of them.
# Their ratings use NOAA Atlas 14 at a point inside each watershed (that file's lat / lon), fetched once from NOAA's
# rainfall frequency server and kept in atlas14_watersheds.json beside the output (a few watersheds per run).

PFDS_PER_RUN = 8
PFDS_MIN = {"15-min": 15, "30-min": 30, "60-min": 60, "3-hr": 180, "6-hr": 360, "12-hr": 720, "24-hr": 1440, "2-day": 2880}


def load_ungauged(path=os.path.join(ROOT, "lookups", "ungauged_watersheds.csv")):
    """[{"watershed", "place", "group", "area", "lat", "lon", "cap", "graph"}] in file order; [] without the file."""
    out = []
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    except OSError:
        return out
    for r in rows:
        r = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
        try:
            out.append({"watershed": r["watershed"].upper(), "place": r.get("place", ""), "group": r.get("group", ""),
                        "area": float(r.get("area_sq_mi") or 0), "lat": float(r["lat"]), "lon": float(r["lon"]),
                        "cap": int(r.get("rating_max_min") or 360), "graph": r.get("graph", "").lower() == "yes"})
        except (KeyError, ValueError):
            continue
    return out


def pfds(lat, lon):
    """NOAA Atlas 14 depths (in) at a point: {minutes: {ari_years: depth}} (scripts/fetch_atlas14.py's request)."""
    sys.path.insert(0, HERE)
    import fetch_atlas14 as A
    volume, rlat, rlon, aris, rows = A.parse(A.fetch(lat, lon))
    out = {}
    for dur, vals in rows:
        m = PFDS_MIN.get(dur.replace(" ", ""))
        if m:
            out[m] = {float(a): v for a, v in zip(aris, vals)}
    if not out:
        raise ValueError("no table")
    return out


def watershed_freq(cache_path, wss, fetcher=pfds, per_run=PFDS_PER_RUN):
    """Atlas 14 for each watershed's point, from the cache; fetches up to per_run missing ones. ({name: by_min}, problems)."""
    try:
        with open(cache_path) as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    problems, n, errs = [], 0, []
    for w in wss:
        c = cache.get(w["watershed"])
        if c and abs(c["lat"] - w["lat"]) < 1e-4 and abs(c["lon"] - w["lon"]) < 1e-4:
            continue
        if n >= per_run:
            break
        n += 1
        try:
            mins = fetcher(w["lat"], w["lon"])
            cache[w["watershed"]] = {"lat": w["lat"], "lon": w["lon"], "minutes": {str(m): {str(a): d for a, d in t.items()} for m, t in mins.items()}}
        except Exception as e:  # noqa: BLE001 - tried again next run
            r = getattr(e, "reason", e)
            errs.append("certificate error" if "CERTIFICATE_VERIFY_FAILED" in str(r) else "timed out" if "timed out" in str(r) else type(r).__name__)
    if n:
        with open(cache_path, "w") as f:
            json.dump(cache, f, separators=(",", ":"))
    freq = {k: {int(m): {float(a): d for a, d in t.items()} for m, t in v["minutes"].items()} for k, v in cache.items()}
    missing = [w["watershed"] for w in wss if w["watershed"] not in freq]
    if missing:   # one short line for all of them (staff, 2026-12-18: eight long error lines filled the page)
        why = f"NOAA's Atlas 14 site didn't answer for {len(errs)} this check ({', '.join(sorted(set(errs)))}); " if errs else ""
        problems.append(f"Ratings for watersheds without a creek gauge: {why}Atlas 14 still to fetch for {len(missing)}, which have no ratings yet")
    return freq, problems


def build_ungauged(products, wss, sheds, freq, now):
    """The "watersheds" part of rrfs.json: forecast, totals, peaks and ratings for each; the time series only for the
    ones marked graph = yes (the others are a table row and a shade on the map)."""
    sys.path.insert(0, HERE)
    from creek_signals import storm_years
    out = {}
    for w in wss:
        e = {"name": w["watershed"], "place": w["place"], "group": w["group"], "area_sq_mi": w["area"], "graph": w["graph"]}
        windows, by_step = forecast_area(e, products, {"lat": w["lat"], "lon": w["lon"], "watersheds": [w["watershed"]]}, sheds, now)
        by_min = freq.get(w["watershed"])
        if by_min and w["graph"] and freq60(by_min):
            e["freq60"] = freq60(by_min)
            if freq_at(by_min, 360):
                e["freq360"] = freq_at(by_min, 360)
        if by_min:
            sz = storm_size(windows, by_min, storm_years, w["cap"])
            if sz:
                sz.update(gauge=None, number=None)
                e["size"] = sz
            e["heavy"] = heavy_spans(by_step, by_min, storm_years, now, w["cap"])
        for key in ("p60", "p15"):
            if key in e:
                e[key].pop("pts", None)
                if not w["graph"]:
                    e[key] = {k: e[key][k] for k in ("points", "how")} | ({"avg": e[key]["avg"]} if key == "p60" else {})
        out[w["watershed"]] = e
    return out


def build(products, creeks_file, points, sheds, now):
    """products: {"60"|"15": (run, steps, grid)}. Returns the "creeks" part of rrfs.json."""
    sys.path.insert(0, HERE)
    from creek_signals import storm_years
    creeks = (creeks_file.get("creeks") or []) + (creeks_file.get("creeks_preview") or [])
    names = {c["id"]: c for c in creeks}
    sensors = creeks_file.get("sensors") or {}
    out = {}
    for cid in sorted(points, key=lambda k: [c["id"] for c in creeks].index(k) if k in names else 99):
        c = names.get(cid, {"id": cid})
        e = {"name": c.get("name") or cid, "watershed": "; ".join(points[cid]["watersheds"])}
        windows, by_step = forecast_area(e, products, points[cid], sheds, now)
        by_min, g = creek_freq(c, sensors)
        if by_min and freq60(by_min):
            e["freq60"] = freq60(by_min)   # Rain Forecast page, 11-day view: what a 6-hour amount would be in one hour
        if by_min and freq_at(by_min, 360):
            e["freq360"] = freq_at(by_min, 360)   # and how a 6-hour amount rates as a 6-hour storm (staff 2026-12-19)
        if by_min:
            from nws_forecast import rating_max_min
            cap = rating_max_min(c)   # the creek's longest rated window (creeks.csv rating_max_min)
            sz = storm_size(windows, by_min, storm_years, cap)
            if sz:
                sz.update(gauge=g.get("label"), number=g.get("number"))
                e["size"] = sz
            e["heavy"] = heavy_spans(by_step, by_min, storm_years, now, cap)
        out[cid] = e
    return out


def freq_at(by_min, minutes):
    """The storm depths for one window ({"1": in, "2": in, "5": in, ...} by return period, years)."""
    d = (by_min or {}).get(minutes) or {}
    return {("%g" % y): round(v, 3) for y, v in sorted(d.items())} or None


def freq60(by_min):
    """The one-hour storm depths, for the cloudburst test (a 6-hour amount as if most of it fell in one hour)."""
    return freq_at(by_min, 60)


def ensemble_area(ens, point, sheds):
    """{"p10": [...], "p50": [...], "p90": [...], "points": n, "how": ...}: the watershed average of each percentile
    per 6-hour step (each file's own grid points inside the watershed)."""
    out = {}
    for q, (run, steps, grid) in ens.items():
        a = assign(grid, {"x": point}, sheds)["x"]
        out[q] = series(grid, a["idx"], len(steps))[0]
        if q == "p50":
            out.update(points=len(a["idx"]), how=a["how"])
    return out


def load_ensemble(fetch, folder, previous, now, problems, notes):
    """{"p10"|"p50"|"p90": (run, steps, grid)} from AQPI's 6-hour ensemble files: downloaded only when the saved run
    is ENSEMBLE_EVERY old, else read from the saved copies (rrfs_raw_e6pNN.csv). Only the files of the newest run."""
    old = (previous.get("ensemble") or {}).get("run")
    due = not old or now - parse_iso(old) >= ENSEMBLE_EVERY
    ens = {}
    for q, rel in ENSEMBLE.items():
        cache = os.path.join(folder, f"rrfs_raw_e6{q}.csv")
        got = None
        if due:
            try:
                text = fetch_retry(fetch, BASE + rel)
                got = parse_csv(text)
                with open(cache, "w", encoding="utf-8") as f:
                    f.write(text)
            except Exception as e:  # noqa: BLE001 - the saved copy, then nothing
                notes.append(f"{rel} didn't download this check ({'timed out' if 'timed out' in str(e) else type(e).__name__})"[:160])
        if got is None:
            try:
                with open(cache, encoding="utf-8") as f:
                    got = parse_csv(f.read())
            except Exception:  # noqa: BLE001
                continue
        if now - got[0] > ENSEMBLE_STALE:
            continue
        ens[q] = got
    if "p50" not in ens:
        if due:
            problems.append("The 11-day outlook (AQPI qpf06p50) isn't available: no run in the last 36 hours")
        return {}
    run = ens["p50"][0]
    for q in ENSEMBLE:   # AQPI posts the three files separately: say which case is missing this check (pages fall back to p50)
        if q != "p50" and (q not in ens or ens[q][0] != run):
            notes.append(f"The 11-day outlook's {'high' if q == 'p90' else 'low'} case (qpf06{q}) isn't posted yet for the {iso(run)} run; the most likely amount stands in")
    return {q: v for q, v in ens.items() if v[0] == run}   # the low and high case only from the same run


def grid_totals(products, now):
    """Every county grid point with its forecast for the next 6 and 24 hours (hourly product; for the staff page's map):
    {"pts": [[lon, lat, in_6h, in_24h], ...], "run": ...}. The 15-minute product's points are the same grid."""
    if "60" not in products:
        return None
    run, steps, grid = products["60"]
    def tot(vals, h):
        return round(sum(v for t, v in zip(steps, vals) if v is not None and now < t <= now + dt.timedelta(hours=h)), 3)
    return {"run": iso(run), "pts": [[round(lon, 4), round(lat, 4), tot(v, 6), tot(v, 24)] for _, lon, lat, v in grid]}


# ---------------------------------------------------------------- log

LOG_HEAD = "run_utc,product_min,creek,step_end_utc,in_avg,in_max"


def append_log(path, products, creeks, now, keep_days=LOG_DAYS):
    """Adds each run not yet in the log (steps with rain only); drops runs older than keep_days."""
    try:
        with open(path) as f:
            lines = f.read().splitlines()
    except OSError:
        lines = []
    if not lines or lines[0] != LOG_HEAD:
        lines = [LOG_HEAD]
    have = {(l.split(",")[0], l.split(",")[1]) for l in lines[1:]}
    added = 0
    for key, (run, steps, _) in products.items():
        if (iso(run), key) in have:
            continue
        for cid, e in creeks.items():
            p = e.get("p" + key) or {}
            for t, a, m in zip(steps, p.get("avg") or [], p.get("max") or p.get("avg") or []):
                if a or m:
                    lines.append(f"{iso(run)},{key},{cid},{iso(t)},{a or 0:g},{m or 0:g}")
                    added += 1
        # a run with no rain anywhere still leaves one row, so it counts as logged
        if not any(l.startswith(f"{iso(run)},{key},") for l in lines[1:]):
            lines.append(f"{iso(run)},{key},,,0,0")
    cut = iso(now - dt.timedelta(days=keep_days))
    lines = [lines[0]] + [l for l in lines[1:] if l[:17] >= cut]
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return added


E6_LOG_HEAD = "run_utc,area,step_end_utc,p10,p50,p90"


def append_e6_log(path, ens, areas, now, keep_days=LOG_DAYS):
    """The 11-day outlook's runs, for checking after a storm what it showed days ahead (staff 2026-12-29): each new
    ensemble run's watershed averages per 6-hour step (step_end_utc is the end of the 6 hours), for every creek and
    graphed watershed, steps where the high case has rain only; runs older than keep_days dropped. Kept apart from
    rrfs_log.csv (whose readers expect the hourly and 15-minute products) in rrfs_e6_log.csv."""
    try:
        with open(path) as f:
            lines = f.read().splitlines()
    except OSError:
        lines = []
    if not lines or lines[0] != E6_LOG_HEAD:
        lines = [E6_LOG_HEAD]
    run = iso(ens["p50"][0])
    added = 0
    if not any(l.startswith(run + ",") for l in lines[1:]):
        steps = ens["p50"][1]
        for area, e in areas.items():
            e6 = e.get("e6") or {}
            lo, mid, hi = e6.get("p10") or [], e6.get("p50") or [], e6.get("p90") or []
            for i, t in enumerate(steps):
                vals = [v[i] if i < len(v) and v[i] is not None else None for v in (lo, mid, hi)]
                if any(vals):
                    lines.append(f"{run},{area},{iso(t)}," + ",".join("" if v is None else f"{v:g}" for v in vals))
                    added += 1
        if not added:   # a dry run still leaves one row, so it counts as logged
            lines.append(f"{run},,,0,0,0")
    cut = iso(now - dt.timedelta(days=keep_days))
    lines = [lines[0]] + [l for l in lines[1:] if l[:17] >= cut]
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return added


# ---------------------------------------------------------------- main

def main(argv, fetch=get, now=None, pfds_fetch=None):
    path = argv[1]
    min_age = float(argv[argv.index("--min-age") + 1]) if "--min-age" in argv else 0
    creeks_path = argv[argv.index("--creeks") + 1] if "--creeks" in argv else os.path.join(os.path.dirname(path) or ".", "creeks.json")
    now = now or dt.datetime.now(UTC)
    previous = {}
    try:
        with open(path) as f:
            previous = json.load(f)
    except (OSError, ValueError):
        pass
    last = previous.get("generated_utc")
    if last and min_age and now - parse_iso(last) < dt.timedelta(minutes=min_age):
        print(f"rrfs: last run {last}, younger than {min_age:g} min; kept")
        return 0
    try:
        with open(creeks_path) as f:
            creeks_file = json.load(f)
    except (OSError, ValueError):
        creeks_file = {}
    problems, products, notes = [], {}, []
    for key, rel in PRODUCTS.items():
        # each file as downloaded is saved (rrfs_raw_60.csv, rrfs_raw_15.csv beside the output), so a download that
        # fails or times out (cw3e-datashare is sometimes slow, staff 2026-12-11) falls back to the last good copy and
        # everything (creeks, watersheds, the county grid) is built from it as before
        cache = os.path.join(os.path.dirname(path) or ".", f"rrfs_raw_{key}.csv")
        try:
            text = fetch_retry(fetch, BASE + rel)
            run, steps, grid = parse_csv(text)
        except Exception as e:  # noqa: BLE001 - one product failing keeps the other
            why = "timed out" if "timed out" in str(e) else f"{type(e).__name__}: {e}"
            try:
                with open(cache, encoding="utf-8") as f:
                    run, steps, grid = parse_csv(f.read())
            except Exception:  # noqa: BLE001 - no saved copy (or a bad one): as before
                problems.append(f"{rel}: {why}"[:200])
                continue
            if now - run > dt.timedelta(hours=30):
                problems.append(f"{rel}: {why}; the saved run ({iso(run)}) is more than 30 hours old"[:200])
                continue
            products[key] = (run, steps, grid)
            msg = f"{LABEL[key]} didn't download this check ({why})"[:160]
            if now - run > STALE[key]:   # behind: CW3E's newer run should be out by now
                problems.append(f"{msg}; still showing the {iso(run)} run")
            else:                        # one missed download, and the saved run is still the latest one expected
                notes.append(f"{msg}; the saved {iso(run)} run is still current")
            continue
        if now - run > dt.timedelta(hours=30):
            problems.append(f"{rel}: run {iso(run)} is more than 30 hours old; not used")
            continue
        products[key] = (run, steps, grid)
        try:
            with open(cache, "w", encoding="utf-8") as f:
                f.write(text)
        except OSError:
            pass
    if not products:
        previous.setdefault("problems", [])
        previous["problems"] = problems
        previous["checked_utc"] = iso(now)
        with open(path, "w") as f:
            json.dump(previous, f, separators=(",", ":"))
        for p in problems:
            print("problem:", p)
        return 0
    points, sheds = load_points(), load_watersheds()
    missing = sorted(w for p in points.values() for w in p["watersheds"] if w not in sheds)
    if missing:
        problems.append("watersheds not found in data/watersheds.geojson: " + ", ".join(missing))
    creeks = build(products, creeks_file, points, sheds, now)
    folder = os.path.dirname(path) or "."
    ens = load_ensemble(fetch, folder, previous, now, problems, notes)
    if ens:
        for cid, e in creeks.items():
            if cid in points:
                e["e6"] = ensemble_area(ens, points[cid], sheds)
    wss = load_ungauged()
    wfreq, wprob = watershed_freq(os.path.join(os.path.dirname(path) or ".", "atlas14_watersheds.json"), wss, pfds_fetch or pfds)
    problems += wprob
    watersheds = build_ungauged(products, wss, sheds, wfreq, now) if wss else {}
    if ens:
        for w in wss:
            if w["graph"] and w["watershed"] in watersheds:
                watersheds[w["watershed"]]["e6"] = ensemble_area(ens, {"lat": w["lat"], "lon": w["lon"], "watersheds": [w["watershed"]]}, sheds)
    result = {
        "generated_utc": iso(now),
        "source": "AQPI / CW3E RRFS rain forecast (QPF), San Mateo County grid points",
        "units": "in",
        "products": {k: {"run": iso(r), "step_min": int(k), "steps": [iso(t) for t in s], "grid_points": len(g)}
                     for k, (r, s, g) in products.items()},
        "creeks": creeks,
        "grid": grid_totals(products, now),
        "ensemble": {"run": iso(ens["p50"][0]), "step_min": 360, "steps": [iso(t) for t in ens["p50"][1]], "have": sorted(ens),
                     "source": "AQPI 6-hour ensemble percentiles (qpf06p10, qpf06p50, qpf06p90)"} if ens else None,
        "watersheds": watersheds,
        "problems": problems,
        "notes": notes,
    }
    # keep a product that failed this time from the previous file (only while its run is under 30 hours old)
    for key in PRODUCTS:
        old = (previous.get("products") or {}).get(key)
        if key not in products and old and now - parse_iso(old["run"]) < dt.timedelta(hours=30):
            result["products"][key] = old
            for cid, e in creeks.items():
                pc = (previous.get("creeks") or {}).get(cid) or {}
                for k in ("p" + key, "peak" + key) + (("totals",) if key == "60" else ()):
                    if pc.get(k) is not None:
                        e[k] = pc[k]
    with open(path, "w") as f:
        json.dump(result, f, separators=(",", ":"))
    # the log: the creeks, and the hourly forecast for the watersheds without a gauge (the 15-minute one for those with a graph)
    n = append_log(os.path.join(os.path.dirname(path) or ".", "rrfs_log.csv"), products,
                   dict(creeks, **{"ws:" + k: v for k, v in watersheds.items()}), now)
    for msg in notes:
        print("note:", msg)
    for k, (r, s, g) in products.items():
        print(f"rrfs {k}-min: run {iso(r)}, {len(s)} steps to {iso(s[-1])}, {len(g)} grid points")
    for cid, e in creeks.items():
        t = e.get("totals") or {}
        print(f"{cid}: {e.get('p60', {}).get('points', e.get('p15', {}).get('points'))} pts ({e.get('p60', e.get('p15', {})).get('how')}) "
              f"6h {t.get('6')} 24h {t.get('24')} 72h {t.get('72')} in" + (f", size {e['size']}" if e.get("size") else ""))
    print(f"rrfs_log.csv: {n} rows added")
    if ens:
        n6 = append_e6_log(os.path.join(os.path.dirname(path) or ".", "rrfs_e6_log.csv"), ens,
                           dict(creeks, **{"ws:" + k: v for k, v in watersheds.items() if v.get("e6")}), now)
        print(f"rrfs_e6_log.csv: {n6} rows added")
    for p in problems:
        print("problem:", p)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
