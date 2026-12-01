"""Tests for fetch_sfcjpa.py with a made-up Contrail site (no network). Run: python scripts/test_fetch_sfcjpa.py"""
import datetime as dt
import json
import os
import sys
import tempfile
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_sfcjpa as F  # noqa: E402

fails = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


NOW = dt.datetime(2026, 1, 5, 21, 0, tzinfo=dt.timezone.utc)   # Jan 5, 1 PM Pacific
FORM = """<html><body><form id="login" method="POST" action="/login/?r=1">
<input type="hidden" name="csrf_token" value="abc123"><input type="text" name="username" placeholder="Username">
<input type="password" name="password"><input type="checkbox" name="remember_me" value="1"><input type="submit" name="login" value="Log In">
<input type="hidden" name="continue" value="naSrxN2U">
</form></body></html>"""
LIST = "<html><body><main>Locations (16 Total)</main></body></html>"


def series(start_h, vals):
    t0 = int((NOW - dt.timedelta(hours=start_h)).timestamp() * 1000)
    return "<script>var plotdata = [{data:" + json.dumps([[t0 + i * 900000, v] for i, v in enumerate(vals)]) + "}];</script>"


class FakeSession:
    def __init__(self, good_login=True, needs_login=True, down=()):
        self.signed = not needs_login
        self.posts, self.urls, self.good, self.down, self.last_url = [], [], good_login, down, None

    def request(self, url, data=None):
        self.urls.append(url)
        self.last_url = url
        if data is not None:
            self.posts.append((url, data))
            if self.good and data.get("username") == "viewer" and data.get("password") == "pw" and data.get("csrf_token") == "abc123":
                self.signed = True
            return "<html>ok</html>"
        if not self.signed:
            return FORM
        if "/list/" in url:
            return LIST
        dev = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["devices[]"][0]
        if dev in self.down:
            raise OSError("timed out")
        return series(2, [7.0, 7.2, 7.4, None, 7.6, 7.9, 8.1, 8.28])


G = [{"key": "pope_chaucer", "label": "Pope-Chaucer bridge", "where": "Palo Alto", "kind": "stage", "unit": "ft", "site_id": 18502,
      "device_id": 1, "order": 31, "levels": [13.0, 16.5, 24.0], "camera": "", "note": ""},
     {"key": "west_bayshore", "label": "West Bayshore Road", "where": "", "kind": "stage", "unit": "ft", "site_id": 18503,
      "device_id": 1, "order": 32, "levels": [8.0, 11.0, 15.5], "camera": "", "note": ""}]

f = F.login_form(FORM)
check("sign-in form: posts to its action, keeps the hidden token and remember-me, finds the user and password fields",
      f[0] == "/login/?r=1" and f[1] == "post" and f[2]["csrf_token"] == "abc123" and f[2]["remember_me"] == "1" and f[3] == "username" and f[4] == "password"
      and f[2]["login"] == "Log In" and f[2]["continue"] == "naSrxN2U")
f2 = F.login_form('<form method="post"><input name="u" type="text"><input name="p" type="password"><button name="go" value="1">Go</button><button type="button" name="x">x</button></form>')
check("sign-in form: a named <button> is sent, a plain button isn't; no action means the same page", f2[0] == "" and f2[2].get("go") == "1" and "x" not in f2[2])
check("sign-in form: none on an ordinary page", F.login_form(LIST) is None)

s = FakeSession()
logs = []
r = F.update({}, NOW, s, "viewer", "pw", G, logs.append)
check("signs in with the form's own fields, posted to Contrail only", s.posts and s.posts[0][0] == F.BASE + "/login/?r=1" and s.posts[0][1]["csrf_token"] == "abc123")
check("the log names the form's fields, never the password", logs and "pw" not in " ".join(logs) and "username" in logs[0])
pc = r["gauges"][0]
check("readings: Pacific time, value, UTC; empty values skipped", len(pc["points"]) == 7 and pc["points"][-1][1] == 8.28
      and pc["points"][-1][2] == "2026-01-05T20:45Z" and pc["points"][-1][0] == "2026-01-05 12:45" and pc["latest"] == pc["points"][-1])
check("graph address: the gauge's device and a 50-hour range in Pacific time",
      any("devices%5B%5D=18502%7C1" in u and "data_start=2026-01-03+11%3A00%3A00" in u for u in s.urls))
check("levels and order carried through", pc["levels"] == [13.0, 16.5, 24.0] and r["read"] == 2 and not r["problems"])

# a gauge that can't be read keeps its last readings
s2 = FakeSession(down=("18503|1",))
r2 = F.update(r, NOW + dt.timedelta(minutes=15), s2, "viewer", "pw", G, lambda m: None)
wb = r2["gauges"][1]
check("one gauge down: its last readings kept, marked with the error", wb["error"] and wb["points"] == r["gauges"][1]["points"] and r2["read"] == 1)

# wrong login: problem, previous data kept, nothing posted elsewhere
s3 = FakeSession(good_login=False)
r3 = F.update(r, NOW, s3, "viewer", "wrong", G, lambda m: None)
check("wrong login: a sign-in problem, every gauge keeps its last readings", any("sign-in" in p for p in r3["problems"]) and all(g["points"] for g in r3["gauges"]))
s4 = FakeSession()
r4 = F.update({}, NOW, s4, None, None, G, lambda m: None)
check("no login set: says so, posts nothing", not s4.posts and any("CONTRAIL_USER" in p for p in r4["problems"]))
s5 = FakeSession(needs_login=False)
r5 = F.update({}, NOW, s5, None, None, G, lambda m: None)
check("no sign-in asked for: reads without one", not s5.posts and r5["read"] == 2)

# a form that posts off-site is never sent the login
class OffSite(FakeSession):
    def request(self, url, data=None):
        if data is None and not self.signed:
            self.last_url = url
            return FORM.replace('action="/login/?r=1"', 'action="https://evil.example/steal"')
        return super().request(url, data)
s6 = OffSite()
r6 = F.update({}, NOW, s6, "viewer", "pw", G, lambda m: None)
check("security: a sign-in form that posts to another site is never sent the login", not s6.posts and any("other than Contrail" in p for p in r6["problems"]))
try:
    F.Session().request("https://evil.example/")
    check("security: the session only reads Contrail", False)
except ValueError:
    check("security: the session only reads Contrail", True)

# the gauge list
gs, probs = F.read_gauges()
keys = [g["key"] for g in gs]
check("sfcjpa_gauges.csv: rain, flows, Stanford, the three Palo Alto gauges with levels, the tide; no problems",
      not probs and keys[:3] == ["rain_wunderlich", "rain_windyhill", "rain_trappers"] and {"waverley", "pope_chaucer", "west_bayshore", "mayfield_tide"} <= set(keys)
      and [g for g in gs if g["key"] == "pope_chaucer"][0]["levels"] == [13.0, 16.5, 24.0])
with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as tf:
    tf.write("key,label,where,kind,unit,site_id,device_id,order,stay_alert_ft,ready_ft,likely_ft,camera_url,note\n"
             "ok,A,,stage,ft,1,1,1,8,11,15,,\nBad Key,B,,stage,ft,1,1,2,,,,,\nc,C,,weird,ft,1,1,3,,,,,\nd,D,,stage,ft,1,1,4,9,8,15,,\n"
             "e,E,,stage,ft,1,1,5,,,,http://x/cam.jpg,\n")
gs2, p2 = F.read_gauges(tf.name)
check("sfcjpa_gauges.csv: bad keys, kinds and levels refused with the row; http camera dropped", [g["key"] for g in gs2] == ["ok", "e"] and len(p2) == 4 and gs2[1]["camera"] == "")
check("series parser: ignores non-numbers", F.parse_series('[[1767600000000,"x"],[1767600900000,2.5]]') and len(F.parse_series('x [[1767600000000,1],[1767600900000,null]] y')) == 1)

# a graph page with Contrail's level lines before the readings (staff, 2026-11-30: the road-level line was read as the creek)
import datetime as _dt
_u = lambda h, m: int(_dt.datetime(2026, 11, 30, h, m, tzinfo=_dt.timezone.utc).timestamp() * 1000)   # noqa: E731
_s, _e = _dt.datetime(2026, 11, 28, 1, 35, tzinfo=_dt.timezone.utc), _dt.datetime(2026, 12, 1, 4, 5, tzinfo=_dt.timezone.utc)
_lines = "".join("[[%d,%s],[%d,%s]] " % (int(_s.timestamp() * 1000), v, int(_e.timestamp() * 1000), v) for v in (28, 20, 16))
_page = "var a=" + _lines + " data: [[%d,4.1],[%d,4.2],[%d,4.15]]" % (_u(2, 0), _u(2, 15), _u(2, 30))
_r = F.parse_series(_page, _s, _e)
check("series parser: level lines (flat, range start to end) left out; the readings kept", [v for _, v in _r] == [4.1, 4.2, 4.15])
check("series parser: only level lines (gauge not reporting) = no readings", F.parse_series("var a=" + _lines, _s, _e) == [])
check("series parser: a real flat series inside the range is kept",
      [v for _, v in F.parse_series("[[%d,3.0],[%d,3.0]]" % (_u(2, 0), _u(3, 0)), _s, _e)] == [3.0, 3.0])

# a gauge quiet for the whole window: its last reading found further back, once an hour; a "latest" from the future dropped
class QuietSession(FakeSession):
    def request(self, url, data=None):
        r = FakeSession.request(self, url, data)
        if data is not None or not self.signed or "/graph/" not in url:
            return r
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        st = dt.datetime.strptime(q["data_start"][0], "%Y-%m-%d %H:%M:%S")
        if (NOW.astimezone(F.TZ).replace(tzinfo=None) - st).days >= 10:   # the two-week look back
            t = int((NOW - dt.timedelta(days=3)).timestamp() * 1000)
            return "<script>var plotdata = [{data:[[%d,0.4],[%d,0.5]]}];</script>" % (t - 900000, t)
        return "<script>var plotdata = [{data:[]}];</script>"
_q = QuietSession()
_bad = {"gauges": [{"key": "pope_chaucer", "latest": ["2026-01-05 13:35", 24.0, "2026-01-05T21:35Z"], "points": []}]}
rq = F.update(_bad, NOW, _q, "viewer", "pw", G[:1], lambda m: None)
gq = rq["gauges"][0]
check("quiet gauge: no readings, the last one found 3 days back, the future 'latest' (24.0) gone",
      gq["points"] == [] and gq["latest"][1] == 0.5 and gq["latest"][2] < "2026-01-03" and gq["looked_back"] == "2026-01-05T21:00Z")
_n = len(_q.urls)
rq2 = F.update(rq, NOW + dt.timedelta(minutes=10), _q, "viewer", "pw", G[:1], lambda m: None)
check("quiet gauge: not looked back again within the hour; its last reading kept", rq2["gauges"][0]["latest"][1] == 0.5 and
      sum(1 for u in _q.urls[_n:] if "/graph/" in u) == 1)

# reading every run in a storm
with tempfile.TemporaryDirectory() as _d:
    _c, _sf = os.path.join(_d, "c.json"), os.path.join(_d, "s.json")
    json.dump({"creeks_preview": [{"id": "sanfrancisquito", "status": {"rain": {"now": True}}}]}, open(_c, "w"))
    _wet = F.storm_now(_c, _sf)
    json.dump({"creeks_preview": [{"id": "sanfrancisquito", "status": {"rain": {"now": False, "level": 0}, "trend": {"trend": "steady"}}}]}, open(_c, "w"))
    _dry = F.storm_now(_c, _sf)
    json.dump({"gauges": [{"key": "stanford_flow", "latest": ["x", 450.0, "x"]}]}, open(_sf, "w"))
    _flow = F.storm_now(_c, _sf)
check("storm cadence: rain now at San Francisquito, or Stanford over 200 cfs; not when dry and low", _wet and not _dry and _flow)

print("\n" + ("All passed" if not fails else f"{len(fails)} failed"))
sys.exit(1 if fails else 0)
