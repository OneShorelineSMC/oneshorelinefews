"""Tests for rrfs.py with made-up AQPI files in their published layout (name, institution, gridpoint, run_time, one
column per step). Real grid points from the 2026-11-20 files are included. Run: python scripts/test_rrfs.py"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rrfs as R  # noqa: E402

fails = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


UTC = dt.timezone.utc
NOW = dt.datetime(2026, 11, 20, 15, 50, tzinfo=UTC)


def lattice():
    """A 3 km grid over the county, with 0.1 in/hour from 16 to 18 UTC and 0.4 in in the hour ending 17 UTC near San Bruno."""
    pts = []
    lat = 37.10
    while lat < 37.85:
        lon = -122.55
        while lon < -122.05:
            pts.append((round(lon, 4), round(lat, 4)))
            lon += 0.034
        lat += 0.027
    return pts


def make_csv(prefix, run, steps, value):
    head = "name,institution,gridpoint,run_time," + ",".join(f"{prefix}_{t:%Y%m%d%H%M}" for t in steps)
    rows = [head]
    for lon, lat in lattice():
        vals = ",".join(f"{value(lon, lat, t):g}" for t in steps)
        rows.append(f"San Francisco Bay Estuaries,SMC_EM,POINT ({lon} {lat}),{run:%Y-%m-%d %H:%M},{vals}")
    # one real row (Visitacion, 2026-11-20 12 UTC run) with its exact point text
    return "\n".join(rows) + "\n"


def v60(lon, lat, t):
    near = abs(lat - 37.63) < 0.03 and abs(lon + 122.43) < 0.04
    if t.hour == 17:
        return 0.4 if near else 0.1
    return 0.1 if t.hour in (16, 18) else 0.0


RUN60 = dt.datetime(2026, 11, 20, 12, tzinfo=UTC)
STEPS60 = [RUN60 + dt.timedelta(hours=h) for h in range(1, 85) if not (h > 24 and (RUN60 + dt.timedelta(hours=h)).hour in (12, 13))]
RUN15 = dt.datetime(2026, 11, 20, 15, tzinfo=UTC)
STEPS15 = [RUN15 + dt.timedelta(minutes=15 * k) for k in range(1, 73)]
F60 = make_csv("qpf01rrfs", RUN60, STEPS60, v60)
# AQPI's 6-hour ensemble percentiles (staff, 2026-12-17): its own coarser grid, 46 steps of 6 hours
ENSRUN = dt.datetime(2026, 11, 20, 12, tzinfo=UTC)
ENSSTEPS = [ENSRUN + dt.timedelta(hours=6 * k) for k in range(1, 47)]


def make_ens(q):
    head = "name,institution,gridpoint,run_time," + ",".join(f"qpf06{q}_{t:%Y%m%d%H%M}" for t in ENSSTEPS)
    rows = [head]
    lat = 37.1
    while lat < 37.85:
        lon = -122.55
        while lon < -122.05:
            vals = ",".join("%g" % ({"p10": 0.0, "p50": 0.05, "p90": 0.4}[q] if k in (3, 4) else 0.0) for k in range(len(ENSSTEPS)))
            rows.append(f"Somewhere,SMC_EM,POINT ({round(lon, 4)} {round(lat, 4)}),{ENSRUN:%Y-%m-%d %H:%M},{vals}")
            lon += 0.025
        lat += 0.025
    return "\n".join(rows) + "\n"


ENS = {R.BASE + rel: make_ens(q) for q, rel in R.ENSEMBLE.items()}
F15 = make_csv("qpf15minrrfs", RUN15, STEPS15, lambda lon, lat, t: 0.1 if t.hour == 16 and t.minute == 30 else 0.0)

run, steps, grid = R.parse_csv(F60)
check("parse: run time in UTC", run == RUN60)
check("parse: step columns read, missing hours stay missing", len(steps) == len(STEPS60) and steps[0] == RUN60 + dt.timedelta(hours=1))
check("parse: every grid point read with its lon/lat", len(grid) == len(lattice()) and grid[0][1] < -122)

real = 'name,institution,gridpoint,run_time,qpf01rrfs_202611201300,qpf01rrfs_202611201400\r\n' \
       'Visitacion Valley-Frontal San Francisco Bay Estuaries,SMC_EM,POINT (-122.40866604419142 37.65224996367108),2026-11-20 12:00,0.0,0.052\r\n' \
       'bad row,SMC_EM,POINT (x y),2026-11-20 12:00,0.0,0.1\r\n'
r2, s2, g2 = R.parse_csv(real)
check("parse: the real file's layout (CRLF, POINT text); a bad point is skipped", len(g2) == 1 and g2[0][3] == [0.0, 0.052] and abs(g2[0][2] - 37.65225) < 1e-4)
try:
    R.parse_csv("name,gridpoint\n")
    check("parse: a file without run_time is refused", False)
except ValueError:
    check("parse: a file without run_time is refused", True)

sheds = R.load_watersheds()
points = R.load_points()
check("lookups: every creek's watershed is in data/watersheds.geojson", all(w in sheds for p in points.values() for w in p["watersheds"]))
a = R.assign(grid, points, sheds)
check("assign: every creek gets at least 2 grid points", all(len(x["idx"]) >= 2 for x in a.values()))
check("assign: the big watersheds use only points inside", a["sangregorio"]["how"] == "inside" and a["sangregorio"]["inside"] >= 5)
check("assign: Butano (no watershed named) uses the nearest points", a["butano"]["how"] == "nearest")
check("assign: San Bruno Creek takes in El Zanjon Creek, its upper watershed (staff, 2026-11-30)",
      points["sanbruno"]["watersheds"] == ["SAN BRUNO CREEK", "EL ZANJON CREEK"])
_g = [("A", -122.40, 37.62, [0.1]), ("B", -122.40, 37.62, [0.1]), ("C", -122.43, 37.619, [0.3])]
_a = R.assign(_g, {"x": {"lat": 37.62, "lon": -122.41, "watersheds": []}}, sheds)["x"]
check("assign: a grid point listed twice in AQPI's file counts once", sorted(_a["idx"]) == [0, 2])
check("in_shape: a point far offshore is in no watershed", not any(R.in_shape(-123.5, 37.5, g) for gs in sheds.values() for g in gs))

# Heavy-or-more stretches against Atlas 14 (1-year 60 min = 0.5 in, 2-year = 0.7; 1-year 15 min = 0.25 in)
from creek_signals import storm_years  # noqa: E402
T0 = dt.datetime(2026, 11, 20, 16, tzinfo=UTC)
h_steps = [T0 + dt.timedelta(hours=k) for k in range(1, 7)]
q_steps = [T0 + dt.timedelta(minutes=15 * k) for k in range(1, 13)]
by_min = {60: {1.0: 0.5, 2.0: 0.7, 5.0: 1.0}, 15: {1.0: 0.25, 2.0: 0.35, 5.0: 0.5}}
hs = R.heavy_spans({60: (h_steps, [0.1, 0.6, 0.2, 0.0, 0.8, 0.0]), 15: (q_steps, [0.0] * 4 + [0.15] * 4 + [0.0] * 4)}, by_min, storm_years, T0)
check("heavy: each stretch with its level, window and start/end; the 15-minute product up to 19:00, the hourly one after",
      [(h["start"][11:16], h["end"][11:16], h["level"]) for h in hs] == [("17:00", "18:00", 1), ("20:00", "21:00", 2)] and hs[1]["minutes"] == 60)
check("heavy: each stretch carries its strongest window's own hours, inside the stretch",
      all(h["start"] <= h["win_start"] < h["win_end"] <= h["end"] for h in hs) and (hs[1]["win_start"][11:16], hs[1]["win_end"][11:16]) == ("20:00", "21:00"))
check("heavy: nothing below the 1-year storm", R.heavy_spans({60: (h_steps, [0.2] * 6)}, by_min, storm_years, T0) == [])
check("heavy: past steps are left out", R.heavy_spans({60: (h_steps, [0.0, 0.6, 0, 0, 0, 0])}, by_min, storm_years, T0 + dt.timedelta(hours=3)) == [])

# watersheds without a creek gauge: Atlas 14 from a fake server (the real one isn't reached in tests)
CALLS = []
def fake_pfds(lat, lon):
    CALLS.append((lat, lon))
    return {15: {1.0: 0.25, 2.0: 0.3, 5.0: 0.4}, 60: {1.0: 0.5, 2.0: 0.6, 5.0: 0.8}, 180: {1.0: 0.9, 2.0: 1.1, 5.0: 1.4},
            360: {1.0: 1.2, 2.0: 1.5, 5.0: 1.9}, 1440: {1.0: 2.0, 2.0: 2.5, 5.0: 3.2}}
R.pfds = fake_pfds
wss = R.load_ungauged()
check("ungauged: the lookup lists 48 watersheds, 10 with a graph, none a FEWS creek's",
      len(wss) == 48 and sum(w["graph"] for w in wss) == 10 and not any(w["watershed"] in ("SAN BRUNO CREEK", "COLMA CREEK") for w in wss))
check("ungauged: every watershed is in data/watersheds.geojson and its point is inside it",
      all(any(R.in_shape(w["lon"], w["lat"], g) for g in sheds.get(w["watershed"], [])) for w in wss))

tmp = tempfile.mkdtemp()
try:
    creeks_file = {}
    try:
        import subprocess
        creeks_file = json.loads(subprocess.run(["git", "show", "origin/data:creeks.json"], capture_output=True, text=True,
                                                cwd=os.path.dirname(os.path.abspath(__file__))).stdout or "{}")
    except Exception:  # noqa: BLE001
        pass
    with open(os.path.join(tmp, "creeks.json"), "w") as f:
        json.dump(creeks_file, f)
    files = dict({R.BASE + R.PRODUCTS["60"]: F60, R.BASE + R.PRODUCTS["15"]: F15}, **ENS)
    out = os.path.join(tmp, "rrfs.json")
    R.main(["rrfs.py", out], fetch=lambda u: files[u], now=NOW)
    d = json.load(open(out))
    sb = d["creeks"]["sanbruno"]
    check("output: inches, both products, steps listed", d["units"] == "in" and set(d["products"]) == {"60", "15"} and len(d["products"]["15"]["steps"]) == 72)
    # the 15-minute run (15 UTC) is newer than the hourly one (12 UTC), so its 18 hours come first: only 0.1 in, at 16:30;
    # the hourly run's 0.4 in hour at 17 UTC on the 20th is replaced, and its next one (the 21st) is the wettest hour
    check("output: totals from the newest run (the 15-minute run's 0.1 in in the next 6 hours)", sb["totals"]["6"] == 0.1 and sb["totals_from"] == "15+60")
    check("output: San Bruno's wettest hour is the hourly run's after the 15-minute run ends", sb["peak60"]["end"] == "2026-11-21T17:00Z" and sb["peak60"]["in"] >= 0.1)
    check("output: wettest 15 minutes", sb["peak15"] == {"in": 0.1, "end": "2026-11-20T16:30Z"})
    if creeks_file.get("sensors"):
        check("output: heavy stretches listed for each creek with Atlas 14", isinstance(sb.get("heavy"), list))
    check("output: each creek's grid points and the county grid with 6- and 24-hour totals (staff page map)",
          len(sb["p60"]["pts"]) == sb["p60"]["points"] and len(d["grid"]["pts"]) == len(lattice()) and len(d["grid"]["pts"][0]) == 4)
    check("output: average never above the wettest point", all(a_ <= m for a_, m in zip(sb["p60"]["avg"], sb["p60"]["max"]) if a_ is not None))
    if creeks_file.get("sensors"):
        check("output: storm size against Atlas 14 at the main gauge", "size" in sb and sb["size"]["number"] in ("41102", 41102))
    E = d["ensemble"]
    check("11-day outlook: the ensemble's run, 46 six-hour steps and all three percentiles",
          E["run"] == "2026-11-20T12:00Z" and len(E["steps"]) == 46 and E["step_min"] == 360 and E["have"] == ["p10", "p50", "p90"])
    check("11-day outlook: each creek's watershed average per step (middle 0.05 in, high case 0.4 in in steps 4 and 5)",
          sb["e6"]["p50"][3] == 0.05 and sb["e6"]["p90"][4] == 0.4 and sb["e6"]["p10"][3] == 0 and sb["e6"]["p50"][0] == 0 and sb["e6"]["points"] >= 2)
    check("11-day outlook: watersheds with a graph get it, table-only ones don't",
          "e6" in d["watersheds"]["SAN PEDRO CREEK"] and "e6" not in d["watersheds"]["BOLSA POINT"])
    if creeks_file.get("sensors"):
        check("11-day outlook: each creek's one-hour storm depths for the burst line (San Bruno: 1-year 0.44 in)",
              abs(sb["freq60"]["1"] - 0.442) < 0.01 and sb["freq60"]["5"] > sb["freq60"]["1"])
        check("the 6-hour storm depths ride along (San Bruno 1-year 6-hour 1.12 in)",
              "freq360" in sb and abs(sb["freq360"]["1"] - 1.12) < 0.02 and sb["freq360"]["5"] > sb["freq360"]["1"])
    check("11-day outlook: saved copies of the three files", all(os.path.exists(os.path.join(tmp, f"rrfs_raw_e6{q}.csv")) for q in R.ENSEMBLE))
    ws = d["watersheds"]
    check("ungauged: 8 Atlas 14 lookups on the first run, the rest to come, noted", len(CALLS) == 8 and any("still to fetch" in p for p in d["problems"]))
    sp = ws["SAN PEDRO CREEK"]
    check("ungauged: San Pedro Creek (graph) has its series, totals and group; a table-only one keeps hourly averages only",
          sp["group"] == "Coastside north" and sp["place"] == "Pacifica" and "max" in sp["p60"] and "totals" in sp
          and set(ws["BOLSA POINT"]["p60"]) == {"points", "how", "avg"} and set(ws["BOLSA POINT"]["p15"]) == {"points", "how"})
    rated = [k for k, v in ws.items() if "heavy" in v]
    check("ungauged: rated where Atlas 14 is cached", len(rated) == 8)
    log = open(os.path.join(tmp, "rrfs_log.csv")).read().splitlines()
    check("log: header and rows with rain only", log[0] == R.LOG_HEAD and all(float(l.split(",")[5]) > 0 for l in log[1:]))
    n = len(log)
    e6log = open(os.path.join(tmp, "rrfs_e6_log.csv")).read().splitlines()
    check("outlook log: header, and San Bruno's high case 0.4 in in step 5", e6log[0] == R.E6_LOG_HEAD
          and any(l.split(",")[1] == "sanbruno" and l.split(",")[5] == "0.4" for l in e6log[1:]))
    check("outlook log: graphed watersheds too, table-only ones not",
          any(l.split(",")[1] == "ws:SAN PEDRO CREEK" for l in e6log) and not any(l.split(",")[1] == "ws:BOLSA POINT" for l in e6log))
    n6 = len(e6log)
    seen = []
    R.main(["rrfs.py", out], fetch=lambda u: seen.append(u) or files[u], now=NOW + dt.timedelta(minutes=30))
    check("11-day outlook: not downloaded again until its run is 5 hours old (the saved copies are used)",
          not any("qpf06" in u for u in seen) and json.load(open(out))["creeks"]["sanbruno"]["e6"]["p90"][4] == 0.4)
    check("log: the same run isn't logged twice", len(open(os.path.join(tmp, "rrfs_log.csv")).read().splitlines()) == n)
    check("outlook log: the same run isn't logged twice", len(open(os.path.join(tmp, "rrfs_e6_log.csv")).read().splitlines()) == n6)
    check("ungauged: the next run fetches 8 more Atlas 14 points", len(CALLS) == 16)
    R.main(["rrfs.py", out, "--min-age", "20"], fetch=lambda u: (_ for _ in ()).throw(AssertionError("fetched")), now=NOW + dt.timedelta(minutes=40))
    check("--min-age: a recent file is kept without fetching", json.load(open(out))["generated_utc"] == "2026-11-20T16:20Z")

    def half(u):
        if "15min" in u:
            raise OSError("down")
        return files[u]
    R.main(["rrfs.py", out], fetch=half, now=NOW + dt.timedelta(hours=1))
    d2 = json.load(open(out))
    check("one product down: the saved copy is used, a note (not a problem) while its run is still current",
          "15" in d2["products"] and d2["creeks"]["sanbruno"].get("p15") and any("15-minute" in p and "still current" in p for p in d2["notes"])
          and not any("15min" in p for p in d2["problems"]))
    check("saved copies kept beside the output", os.path.exists(os.path.join(tmp, "rrfs_raw_60.csv")) and os.path.exists(os.path.join(tmp, "rrfs_raw_15.csv")))

    def slow(u):
        raise OSError("<urlopen error timed out>")
    R.main(["rrfs.py", out], fetch=slow, now=NOW + dt.timedelta(hours=2))
    d3 = json.load(open(out))
    check("both time out (staff, 2026-12-11): everything built from the saved copies, watersheds and county grid too",
          d3["creeks"]["sanbruno"]["peak60"] and "max" in d3["watersheds"]["SAN PEDRO CREEK"]["p60"] and d3["grid"]
          and d3["watersheds"]["SAN PEDRO CREEK"]["totals_from"] == d["watersheds"]["SAN PEDRO CREEK"]["totals_from"]
          and not any("qpf" in p or "forecast" in p for p in d3["problems"]) and len([n for n in d3["notes"] if "qpf06" not in n]) == 2 and all("timed out" in n for n in d3["notes"])
          and d3["creeks"]["sanbruno"]["e6"]["p90"][4] == 0.4)
    R.main(["rrfs.py", out], fetch=slow, now=NOW + dt.timedelta(hours=11))
    d4 = json.load(open(out))
    check("still failing once the next run should be out: a problem naming the run shown",
          any("hourly forecast" in p and "still showing the 2026-11-20T12:00Z run" in p for p in d4["problems"])
          and any("15-minute" in p for p in d4["problems"]))
    calls = []

    def flaky(u):
        if "qpf06" in u:
            return files[u]
        calls.append(u)
        if len(calls) == 1:
            raise OSError("<urlopen error timed out>")
        return files[u]
    R.main(["rrfs.py", out], fetch=flaky, now=NOW + dt.timedelta(hours=3))
    check("a failed download is tried once more", len(calls) == 3 and not json.load(open(out))["notes"])
    old = make_csv("qpf01rrfs", RUN60 - dt.timedelta(days=2), STEPS60, v60)
    R.main(["rrfs.py", out], fetch=lambda u: old if "qpf01" in u else F15, now=NOW)
    check("a run over 30 hours old isn't used", any("30 hours" in p for p in json.load(open(out))["problems"]))
finally:
    shutil.rmtree(tmp)

# totals from the newest run: a newer 15-minute run's hours first, then the older hourly run (staff, 2026-12-03)
_U = R.UTC
_t0 = dt.datetime(2026, 12, 3, 15, 0, tzinfo=_U)
_q = [_t0 + dt.timedelta(minutes=15 * i) for i in range(1, 13)]           # 3 hours of 15-minute steps
_qv = [0.0, 0.0, 0.0, 0.0, 0.13, 0.09, 0.21, 0.18, 0.01, 0.0, 0.0, 0.0]    # a burst in the second hour: 0.61 in
_h = [_t0 + dt.timedelta(hours=i) for i in range(1, 7)]
_hv = [0.05, 0.1, 0.05, 0.2, 0.0, 0.0]
_prod = {"15": (_t0 - dt.timedelta(hours=3), _q, []), "60": (_t0 - dt.timedelta(hours=9), _h, [])}
_hs, _vs, _m = R.hourly_best(_prod, {15: (_q, _qv), 60: (_h, _hv)})
check("newest run: the 15-minute run's 3 hours, then the hourly run's hours after them", _m == "15+60" and _vs == [0.0, 0.61, 0.01, 0.2, 0.0, 0.0])
_prod2 = {"15": (_t0 - dt.timedelta(hours=9), _q, []), "60": (_t0 - dt.timedelta(hours=3), _h, [])}
check("newest run: the hourly run alone when it's the newer one", R.hourly_best(_prod2, {15: (_q, _qv), 60: (_h, _hv)})[2] == "hourly")

# AQPI posts the three outlook files separately (2026-12-30: the 18Z p90 wasn't up yet, and the pages broke on it):
# the run's p50 still loads, the missing case is named in the notes
import tempfile as _tf
def _f90(u):
    if "p90" in u:
        raise OSError("not posted")
    return ENS[u]
_pr, _no = [], []
_e = R.load_ensemble(_f90, _tf.mkdtemp(), {}, ENSRUN + dt.timedelta(hours=3), _pr, _no)
check("11-day outlook: a missing p90 file leaves p10 and p50, with a note and no problem",
      sorted(_e) == ["p10", "p50"] and not _pr and any("high case (qpf06p90)" in n for n in _no))

print("\nAll passed" if not fails else f"\n{len(fails)} FAILED")
sys.exit(1 if fails else 0)
