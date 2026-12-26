# FEWS thresholds: basis, data sources and sign-off

What each number on the FEWS pages is, where it came from, and whether it has been checked. The numbers
themselves live in the CSV files in this folder (see [README.md](README.md)); this file explains them.

**Status key:** **Confirmed** = checked against its source and signed off · **From source, not yet signed off** ·
**Provisional** = a working value, expected to change · **To document** = the basis isn't written down yet.

Fill in "Checked by / on" here (and in the CSV row's `checked_by` / `checked_on`) when a value is reviewed.

---

## Terms

**Names.** **OneRain** is the County's existing gauge system and its dashboards, which many staff call "FEWS".
**FEWS 2026 Update** ("2026 Update" for short) is the new public creek and tide status site in this repository, built
on OneRain's gauge data. In this document "FEWS" means the 2026 Update; the fact sheets say "2026 Update" throughout
and compare it with OneRain.

**Shared vocabulary** (fact sheets, review workbook and meetings):
- **Threshold:** any set value that changes a color or a status, in either system.
- **Flood level** and **indicator:** the two kinds of 2026 Update threshold. An indicator is shown on the page (the
  rain indicator Heavy / Very heavy / Intense, and rising fast); below and in RISING_FAST_BASIS.md it is sometimes still
  called an "alert" or "alert level". It is never a text message.
- **Status:** the 2026 Update's one overall message per creek (Flooding likely, Be ready, Stay alert, No alerts).
- **OneRain threshold:** a named level on a OneRain sensor (e.g. Flood Watch, 3.25 ft); it colors that gauge's readings
  and graph and has a OneRain severity (Informational, Warning, Alert, Critical). It sends nothing by itself.
- **OneRain dashboard color:** a green/orange/red range on a OneRain dashboard reading, set separately from thresholds.
- **Text alert:** a text message sent to people. Only OneRain sends these (to Public Works and emergency responders),
  through *alarm* rules (Administration > Alarms), which may use thresholds. The 2026 Update sends no text alerts.

FEWS uses "threshold" for three different kinds of value. Only the first says anything about flooding.

**Threshold:** a set value of something FEWS measures (creek height, a rain total, or how fast the creek rises) at
which the pages change what they show or who is alerted.

| Kind | What it says | Tied to flooding? | Where it's set | Creeks |
|---|---|---|---|---|
| **Flood level** | The creek (or rain) has reached a point linked to an effect downstream, such as how full the channel is or water on a road | **Yes**, if its meaning is recorded | `thresholds.csv` (§1 creek heights, §2 rain triggers) | Colma, San Bruno, Belmont, Atherton |
| **Rain alert level** | How rare the rain is at a gauge: Heavy = 1-year, Very heavy = 2-year, Intense = 5-year storm | No: rainfall frequency isn't flood frequency | `rain_frequency.csv` (§8) | All |
| **Rising fast** (an alert level) | How quickly the creek is rising, e.g. 0.5 ft in an hour | No: a rate, not a height | `creek_gauges.csv` `rise_ft`, `settings.csv` (§11) | All with a creek gauge |

Notes:
- **Not every flood level means flooding.** On Colma, Belmont and Atherton, Flood Monitoring and Flood Watch are 50%
  and 75% of the channel's capacity downstream, so the water is still in the channel. Only Flood Warning (100%,
  "flooding likely") and Atherton's Roadway Flooded mean water outside the channel. Nobody has recorded what San
  Bruno's levels mean, and nobody has recorded who set any of the OneRain levels, or from what study (§1).
- **Belmont's rain triggers** are flood levels for rain: they set the creek to "Flooding likely". The rain + tide
  value came from an analysis of 2022–2025 events (§2).
- **OneRain's own levels** (checked Oct 17, 2026 from OneRain's public sensor pages): the Colma, San Bruno, Belmont and
  Atherton gauges carry the same levels as FEWS. OneRain also set flood levels on four USGS gauges that FEWS had no
  levels for (San Francisquito at Stanford, Pilarcitos at Half Moon Bay, San Gregorio, Pescadero); FEWS adopted them
  on Oct 17, 2026 (§1). Butano Creek near Cloverdale Road's OneRain levels (on its backup sensor) are used for Butano Creek since Oct 20, 2026. Who set them, and from what, isn't recorded; some upper levels were never reached in 2008–2026 (for
  example Pilarcitos Flood Warning 17.0 ft against a highest reading of 14.64 ft, Dec 31, 2022). Values and how often the
  USGS record reached each one are in `onerain_dashboard_thresholds.csv` and on the fact sheets.
- **Big-storm level** is used only to test rising fast ([RISING_FAST_BASIS.md](RISING_FAST_BASIS.md) §5). It is the
  gauge's lowest flood level (Flood Monitoring) where there is one. Otherwise it is the median yearly peak, a typical
  yearly high (about a 2-year event). That is a statistical stand-in, **not** a flood level. On those creeks, "big
  storms warned first" means warned before a typical yearly high, not before flooding.

**Linked to flooding** (shown on each [fact sheet](factsheets/README.md)):

| | Meaning | Creeks |
|---|---|---|
| **Yes** | Flood levels at the creek gauge, with their meaning recorded | Colma, Belmont, Atherton |
| **Partly** | Flood levels are set, but their meaning isn't recorded | San Bruno |
| **Yes (OneRain's levels, Oct 17)** | Flood levels copied from OneRain, with OneRain's own descriptions; basis not recorded | San Francisquito, Pilarcitos, San Gregorio, Pescadero, San Mateo (converted from flow) |
| **No** | Indicators only: status comes from rain and rising fast | Green Hills |

**To link a creek to flooding:** find the creek height at each gauge where the creek leaves its banks or floods a
road. Sources: a survey of the bank and road elevations tied to the gauge's zero, a hydraulic study, or a past flood
with gauge readings at the time (for example, Green Hills on Nov 17, 2025). Where the National Weather Service
publishes a flood stage for a USGS gauge, record it as a starting point. Then add the levels to `thresholds.csv`
with their meaning and source, and the creek's status will use them ahead of the alert levels (§10).

---

## 1. Creek flood levels (stage, ft) — `thresholds.csv`

All stage values are **gauge height in feet at each OneRain sensor** (the gauge's own zero), not a tidal datum.
Source for all rows: the OneRain sensor threshold settings, copied October 2026. The four USGS-gauge rows were added
on Oct 17, 2026 so the 2026 Update matches OneRain where it had no levels of its own (staff decision); they apply to
those creeks' status, which is staff preview only for now. Green Hills and Pescadero at Stage Road have no OneRain levels;
San Mateo's are on flow and are converted (row below). For USGS gauges, gauge height is the USGS gauge height, the same number OneRain shows.

| Creek · gauge | Monitoring | Watch | Warning | Above Warning | Meaning of the levels | Status | Checked by / on |
|---|---|---|---|---|---|---|---|
| Colma · Orange Memorial Park (41101) | 3.40 | 5.00 | 6.75 | — | 50% / 75% / 100% channel capacity exceedance downstream (100% = flooding likely) | From source, not yet signed off | |
| San Bruno · First Avenue (41102) | 2.40 | 3.60 | 4.80 | — | **To document.** Probably 50% / 75% / 100% channel capacity like Colma: 2.40 and 3.60 are exactly 50% and 75% of 4.80 (inferred from the values, Nov 8, 2026; not confirmed by the source). Gauge is tidal | To document | |
| Belmont · Old County Rd (41104) | 2.25 | 3.25 | 4.00 | — | 50% / 75% / 100% channel capacity exceedance downstream | From source, not yet signed off | |
| Atherton · Alameda de las Pulgas (41107) | 3.18 | 4.60 | 5.65 | 10.40 "Roadway Flooded": the spill elevation, same datum as the gauge (Summer, Oct 29, 2026); line always drawn, reason "Water is spilling onto the road at Alameda de las Pulgas" | 50% / 75% / 100% channel capacity downstream of Caltrain | From source, not yet signed off | |
| Atherton · upstream of Caltrain (41106) | 2.80 | 4.10 | 5.50 | — | same as above; probe is 0.37 ft above channel bottom | From source, not yet signed off | |
| San Francisquito · Stanford (USGS 11164500) | 11.00 | 12.00 | 12.80 | — | OneRain's descriptions: potential flooding / flooding likely / projected flooding in downstream reaches | From OneRain, added Oct 17, 2026; not yet signed off | |
| Pilarcitos · Half Moon Bay (USGS 11162630) | 7.50 | 9.10 | 17.00 | 24.00 "Major Flood Stage" (damaging flooding) | OneRain's descriptions: potential flooding / flooding probable with continued rain / flooding likely in downstream reaches. Flood Warning and Major were never reached in WY2008–2026 (highest 14.64 ft, Dec 31, 2022) | From OneRain, added Oct 17, 2026; **check the upper levels** | |
| San Gregorio · San Gregorio (USGS 11162570) | 15.00 | 17.70 | 21.00 | 25.00 "Major Flood Stage" (damaging flooding) | OneRain's descriptions, as for Pilarcitos. Flood Warning and Major never reached in WY2008–2026 (highest 18.74 ft) | From OneRain, added Oct 17, 2026; **check the upper levels** | |
| Pescadero · near Pescadero (USGS 11162500) | — | 11.20 | 13.25 | — | OneRain's descriptions: Watch = flooding likely; Warning = projected flooding in downstream reaches. OneRain has no Monitoring level here | From OneRain, added Oct 17, 2026; not yet signed off | |
| San Mateo · below Crystal Springs Reservoir (USGS 11162753) | — | 6.70 | 7.00 | — | OneRain sets these on **flow**: Watch = 200 cfs ("flooding probable with continued rain"), Warning = 250 cfs ("active flooding likely to occur downstream"). Converted to gauge height from paired USGS readings, 2023–2026 (200 cfs ≈ 6.70 ft, 250 cfs ≈ 6.98 ft). The rating can shift; recheck after big storms. Flow reached 200 cfs in 3 and 250 cfs in 2 of 19 water years (highest 326 cfs, WY2017) | From OneRain, converted; added Oct 17, 2026; not yet signed off | |

Open questions:
- Who set the OneRain thresholds and from what analysis (hydraulic model, surveyed bank/road elevations,
  observed events)? Record the study or memo here.
- San Bruno at First Avenue: what the three levels mean, and whether they hold at high tide (the gauge rises
  and falls with the tide). Gauge zero in NAVD88 is unknown, so stage can't yet be compared with the tide.

## 2. Rain triggers — `thresholds.csv`

Only Belmont Creek has rain triggers. Colma, San Bruno and Atherton have none (see open items).

| Trigger | Value | Basis / source | Status | Checked by / on |
|---|---|---|---|---|
| Belmont 30-minute rain | ≥ 0.20 in at Old County Rd rain gauge | Belmont Creek OneRain dashboard (Oct 2026) | From source; **confirm against its OneRain alarm rule** | |
| Belmont 4-hour rain + high tide (OneRain rule #34 turned back on Dec 25, 2026 and the row restored the same day; the forecast pages now flag only where the forecast meets this rule: the 4-hour total at or above 0.42 in while the forecast tide is at or above 6.32 ft, at the same time, as OneRain checks it) | ≥ 0.42 in and Redwood City tide ≥ 6.32 ft NAVD88 | OneRain alarm rule "Rainfall and Tide (Belmont)" #34: 4 Hr Accumulation ≥ 0.42 in and OneRain Redwood City Tide Elevation ≥ 7.5 ft. OneRain's tide is MLLW; 7.5 − 1.18 = 6.32 ft NAVD88. Rain value from analysis of 2022–2025 events. | From source; **rule #34 shows "Off" in OneRain — check whether its emails are sent** | |

Open: rain thresholds for color-coding rain totals on the other creeks (amounts per window and level), and
whether they should count toward creek status.

## 3. Rain totals shown — `creeks.csv` (`rain_windows_min`)

**All creeks: 15 min, 30 min, 1 hr** (Oct 21, 2026: OneShoreline management, "more in line with what people need for
warnings"). Before that, most creeks matched their OneRain dashboards (Colma 1, 6, 24 hr; Belmont 30 min, 1, 4, 24 hr;
Atherton 30 min, 1, 24 hr; San Bruno 15 min, 30 min, 1, 3, 24 hr; the others 30 min, 1, 3, 24 hr).

These are only the totals printed on the creek cards, creek pages and kiosk. They don't change any status: rain
triggers keep their own windows (Belmont's 4-hour rain + tide trigger still has its own line and graph), and the rain
level (Heavy, Very heavy, Severe) still compares every duration from 15 minutes to 2 days with NOAA Atlas 14 (§8), so a
long, steady storm can be "Heavy" while the 15-minute to 1-hour totals look small.

With two rain gauges (San Bruno), the creek cards show the larger of the two totals for each window.

## 4. Tide reference levels — `tide_stations.csv`

All tide heights on the pages are **ft NAVD88**. NOAA station datums (current National Tidal Datum Epoch).

**Datum decision (Oct 16):** the pages switched to ft MLLW on Oct 16 (NOAA's native datum) and went back to NAVD88 the same day. The flood level (8.5), the King Tide / 1-year tide (8.3), the SF Bay Tidal Datums and Extreme Tides Study and staff and partners all use NAVD88. The pages ask NOAA for `datum=NAVD`, so NOAA applies its own published offset (NAVD88 = MLLW − 1.18 ft at Redwood City); there is no conversion of ours to go wrong. Older reports can use a slightly different offset (the 2016 study's NOAA table gives −1.10 at Redwood City, about 0.08 ft off today's).

| Station | MHHW (ft NAVD88) | Basis | Status | Checked by / on |
|---|---|---|---|---|
| Redwood City 9414523 | 7.02 | NOAA datums: MHHW 8.20 ft MLLW; NAVD88 is 1.18 ft above MLLW | From source, not yet signed off | |
| Alameda 9414750 | 6.37 | NOAA datums for 9414750 (metadata API, epoch 1983–2001: MHHW 9.93 and NAVD88 3.56 ft above station datum; checked Nov 21, 2026) | From source, not yet signed off | |
| San Francisco 9414290 (San Bruno tide blend, §4f) | 5.90 | NOAA datums for 9414290 (metadata API, epoch 1983–2001: MHHW 11.82 and NAVD88 5.92 ft above station datum; checked Nov 21, 2026) | From source, not yet signed off | |
| Monterey 9413450 (Coastside Tides) | 5.48 | NOAA datums API, epoch 1983–2001 (checked Oct 16): MHHW 8.72 and NAVD88 3.24 ft above station datum; MHHW 5.34 ft MLLW; MLLW is 0.14 ft above NAVD88; HAT 7.21 ft NAVD88. NOAA West Coast OFS (WCOFS) station, so the NOAA projection is available | From source, not yet signed off | |

**MHHW is a placeholder threshold.** It is the "average high tide" line on every tide graph, the threshold for
"tides above MHHW" (Bay Tides tab, Tides page, home page), and the high-tide test for any rain trigger without its
own tide level. OneShoreline intends to replace it with tide levels tied to known impacts.

Redwood City datum crosswalk (NOAA datums page; NAVD88 = MLLW − 1.18 ft), for reference and the planned
datums page:

| Datum | ft MLLW | ft NAVD88 |
|---|---|---|
| Highest observed | 10.79 | 9.61 |
| Highest astronomical tide (HAT) | 9.71 | 8.53 |
| MHHW | 8.20 | 7.02 |
| Belmont rule #34 tide level | 7.50 | 6.32 |
| MHW | 7.57 | 6.39 |
| MSL | 4.40 | 3.22 |
| NAVD88 zero | 1.18 | 0.00 |
| MLLW | 0.00 | −1.18 |


`mllw_to_navd88_ft` (−1.18 for Redwood City) also converts OneRain's Redwood City tide readings (MLLW) to NAVD88 on
the sensor map. Alameda's is blank because its OneRain tide site isn't public.

**FYI: NOAA's derived high tide flood thresholds (reference only; not used by the pages).** NOAA's Coastal
Inundation Dashboard shows "minor / moderate / major flooding" lines at each tide station (Alameda: minor flooding
at 8.5 ft MLLW). Where the National Weather Service has not set official coastal flood levels, these come from
*Patterns and Projections of High Tide Flooding Along the U.S. Coastline Using a Common Impact Threshold* (Sweet et
al., NOAA Technical Report NOS CO-OPS 086, 2018), which fitted official NOAA thresholds at tide gauges against each
gauge's tide range (GT = MHHW − MLLW):

- **Minor:** 1.04 × GT + 0.50 m above MLLW, i.e. about 0.5 m (1.6 ft) plus 4% of the tide range above MHHW
  (§2.0, Figure 3, p. 8; fitted at 66 gauges, ±0.19 m). This is the threshold NOAA uses to count high tide flood days.
- **Moderate / major:** the report gives 0.80 m (±0.25) and 1.17 m (±0.39) plus a "3–4%" tide-range factor; the
  exact factors weren't in the text we read, so the values below use 1.03 and 1.04 and are **approximate**.
- The report says derived thresholds are "not to supplant knowledge about local flood risk"; NWS levels, where set,
  are for emergency response and can differ.

| Station | GT | Minor | Moderate (approx.) | Major (approx.) |
|---|---|---|---|---|
| Redwood City 9414523 | 8.20 ft (MHHW, from this table) | 10.2 ft MLLW = **9.0 ft NAVD88** (2.0 ft above MHHW) | 11.1 ft MLLW = 9.9 ft NAVD88 | 12.4 ft MLLW = 11.2 ft NAVD88 |
| Alameda 9414750 | about 6.6 ft (backed out of NOAA's 8.5; to verify on the NOAA datums page) | 8.5 ft MLLW (NOAA dashboard) = about 8.3 ft NAVD88 | about 9.4 ft MLLW | about 10.7 ft MLLW |

Our provisional Redwood City flood level (`TIDE_RED_FT_RWC`, 8.5 ft NAVD88, §5) is about 0.5 ft below NOAA's derived
minor threshold there. That can be right (it is a staff working level for low spots near the Bay), but it is worth
weighing when the level is confirmed against known flooding. The official values can be read from NOAA's metadata API
(`https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/<id>/floodlevels.json`: `nos_minor`,
`nos_moderate`, `nos_major`, `nws_minor` …; datum not stated in the docs, to confirm); not yet read here.

### 4b. After the NOAA projection: recent offset, fading, then a seasonal outlook (Oct 21, 2026; revised Oct 23, 2026; provisional)

NOAA's projection (its Bay and West Coast models, `ofs_water_level`) runs about 2–3 days ahead. After it, the tide table
alone leaves out a Bay that has been running high for weeks, for example in an El Niño winter. The pages use three
steps, each as far ahead as NOAA's own research supports:

| How far ahead | Height used | Shown as |
|---|---|---|
| While the NOAA projection lasts (≈ 3 days) | NOAA projection | status colors, banners (§4) |
| From then to `BAY_OFFSET_AHEAD_DAYS` (42 days, 6 weeks) | tide table + the recent offset, **fading** toward the expected level (damped persistence) | "≈" heights in the Tides page day list and graph; "Possible flood level" days (dashed red), never a status |
| From 6 weeks to the end of the calendar (≈ 7 months) | the same formula: by then mostly the **expected level** (usual for the month + El Niño in Nov–Mar) | a seasonal outlook line under the calendar and dashed red rings; listed with the forecast and estimate days |

**1. Recent offset** (`scripts/tide_offset.py`, data branch `tide_offset.json`, once a day): for each of the last
`BAY_OFFSET_DAYS` (30) whole days, the day's average of NOAA's measured water level minus NOAA's tide table (6-minute
data; a day counts if at least 80% of its readings are there); the offset is the average of those daily averages, if
at least two thirds of the days count. Redwood City, Alameda and Monterey. Daily averages over a month keep storm surges
out (a 2 ft surge for 6 hours moves it about 0.02 ft) and keep slow rises such as El Niño.

**2. Fading (damped persistence), up to 6 weeks.** NOAA's high tide flooding research (Dusek et al. 2022, the basis of
NOAA's Monthly High Tide Flooding Outlook) carries the recent monthly sea level anomaly forward **damped**, not held
constant, because its correlation "drops quickly between 1 and 3 months"; on the continental West Coast the gain at
3 months was mostly not significant. A 2025 subseasonal study found useful skill at California gauges out to about
6 weeks. So, for a high tide *d* days ahead:

  height = tide table + base(then) + (offset − base(now)) × r1^(d / 30.4)

where base = the usual height above the tide table for that month plus El Niño's usual effect in its months (step 3),
and r1 is the lag-1 month autocorrelation of the monthly departures at San Francisco (step 3; 0.62 on Oct 23, 2026).
One formula for every lead time, as in NOAA's model: the recent part fades by itself (about a third left after 2
months, 5% after 6), so there is no jump at 6 weeks; 6 weeks only decides how the result is shown. Without the
outlook data the offset is used as it is. Shown only when the water has run at least `BAY_OFFSET_MIN_FT` (0.1 ft) higher than the tide table, the offset is
less than `BAY_OFFSET_MAX_AGE_HOURS` (48) old and `BAY_OFFSET_SHOW` = 1. Where (revised Oct 23 after staff review: the
recent offset must show in the near term): the Tides page 7-day list as "≈" heights with "Possible flood level" or
"Higher than usual", a dotted "Estimate (≈)" line on its graph and a one-line note; the calendar card's list "Tides
that could reach the flood level" (forecast, estimate and outlook days together); the calendar's dashed red rings
(Tides page and kiosk); the Shoreline page. Within the 7-day day lists the kiosk still
uses the offset as it is (over one week the fading is small). Never a status, a headline color or a King Tide star.

**3. Seasonal outlook, 6 weeks to 7 months** (computed weekly in `tide_offset.py`, `outlook()`):
- **Usual height above the tide table** for each month: NOAA monthly mean sea level at **San Francisco (9414290)**,
  the Bay's long record, minus the month's mean NOAA tide table, over the last 20 years; fitted as a linear trend (sea
  level rise since the tide table's datum epoch) plus a seasonal part by calendar month, evaluated for each coming
  month. San Francisco stands for the Bay: monthly departures are coherent across the Bay, and Redwood City's record
  has gaps. (Like NOAA's model: trend + seasonal climatology.)
- **El Niño / La Niña:** the monthly departures (after trend and season) in Nov–Mar regressed on NOAA CPC's Oceanic
  Niño Index for the same season, over the same 20 years: ft per °C. Used only when the relationship is significant
  (|r| > 2/√n) and the latest ONI is at least `ENSO_MIN_ONI` (0.5, NOAA's El Niño / La Niña threshold) from 0, and
  only in Nov–Mar. The latest observed ONI stands for the coming winter (ENSO events usually last through it). NOAA's
  Annual High Tide Flooding Outlook also uses the ONI forecast, but gives yearly flood-day counts and lists no San
  Francisco Bay station.
- **Shown** under the calendar (Tides page and kiosk) as one line: the usual height range, the El Niño addition when
  used, and the days whose tide table plus that would reach the flood level, marked "an outlook from past years, not a
  forecast". `TIDE_OUTLOOK_SHOW` = 1; not older than `TIDE_OUTLOOK_MAX_AGE_DAYS` (21). NOAA unreachable: the last
  outlook is kept; CPC unreachable: no El Niño part.

**Sources:** Dusek, G. et al. (2022), *A novel statistical approach to predict seasonal high tide flooding*, Frontiers in
Marine Science, doi:10.3389/fmars.2022.1073792; NOAA CO-OPS, *NOAA High Tide Flooding Outlooks* (methodology),
repository.library.noaa.gov/view/noaa/70863; *Assessing subseasonal forecast skill for use in predicting US coastal
inundation risk*, Ocean Science 21, 1761 (2025); NOAA CPC Oceanic Niño Index (oni.ascii.txt).

**King Tides** (Oct 23, 2026): no longer pointed to on their own (no "Next King Tide" line, no King Tide card). With
the Bay running high, ordinary tides now go above the 1-year tide, so pointing to the tide table's King Tide days sent
people to the wrong dates. The stars and the King Tide list stay in the full calendar.
**Dropped** (Oct 24, 2026): no "King Tide" designation anywhere (no stars, no purple days, no King Tide list or graph
line, on the Tides page, kiosk or home page). Calling out the tide table's 1-year-tide days made them look like the
riskiest days while ordinary tides were already higher. The 1-year tide (8.3 ft NAVD88 at Redwood City) is quoted only
in the calendar's footnote, for reference. (It is the 1-year tide, about once a year on average, not the 1% annual
chance tide, which is far higher.)
**Astronomical high tide mark** (Oct 28, 2026): days whose tide-table highest tide reaches the 1-year tide
(`KING_TIDE_FT_RWC` 8.3 ft; Coastside `KING_TIDE_FT_MRY` 6.87 ft, provisional) get a small neutral moon (☾) in the corner
of the calendar day, on the Tides page and the kiosk, with a key line and the words "Astronomical high tide" in the
tapped-day line and screen-reader label (`tide_day_astro`, `tide_day_astro_short`; `TSN.astroDays()` in tide_season.js).
No color, no alert, no "King Tide" name: it says the moon and sun alone bring a high tide, not that the day is risky. The
flood level and the Bay running high still decide the colors. 2026-27 season: Nov 25, Dec 23, Dec 24.

**To review:** the 6-week limit, the 20-year window, using San Francisco for the whole Bay, the latest observed ONI
standing for the winter (a staff override could be added), and showing a Bay running lower too.

**Nov 10, 2026 (staff): scenarios and a 14-day offset.** After comparing with a peer's San Francisco tracker:
- **Offset window 14 days** (`BAY_OFFSET_DAYS`, was 30), still measured at high tide: reacts sooner when the Bay rises or falls (NWS's ETSS uses 5 days).
- **Scenario model** (`TIDE_SCENARIOS_SHOW` = 1; `tide_offset.py` `scenarios()`, weekly): San Francisco monthly mean sea level since 1950, detrended and deseasonalized. For each lead of 1 to 9 months, a regression on this month's departure and the Oceanic Niño Index, using start months within a month of the current one. The **middle path** replaces "usual + El Niño" in the estimate (step 2 above) and the outlook (step 3). The **high path** adds the model's out-of-sample misses in 1982–83 and 1997–98 (El Niño winters that kept building); the **low path** adds its miss in 2015–16 (peaked early and faded). A 3-month centred running mean is applied; the paths are kept ordered low ≤ middle ≤ high. Three plausible paths, not probabilities.
- **Back-test** (leave-one-winter-out, start month October, 1950–2025): error 0.13 ft one month ahead vs 0.14 for the damped persistence used before; 0.18 vs 0.20 at two months; about the same beyond four months. Misses in strong El Niño winters: +0.36 ft at one month (high winters), −0.28 ft (2015–16).
- **Caution:** October 2026 was already above the highest monthly departure on record at San Francisco (+0.95 ft above trend, March 1983), so all three paths extrapolate. A peer's tracker using the same approach found November 2026 running at its high scenario. The Tides page says which path the Bay is following now (the whole-day offset against each path's level for today).
- Data mirrors used for the back-test: NOAA monthly means at 9414290 and CPC's ONI; the data job reads both from NOAA directly.

**"Flood level\*" vs "Possible flood level\*" (Nov 21, 2026; provisional).** After the NOAA projection, a day whose
estimate reaches the flood level says **Flood level\*** (orange fill, dashed edge; \* = estimate, explained under the
days) when the estimate is
`TIDE_LIKELY_MARGIN_FT` (0.6 ft) or more above it and the day is within `TIDE_LIKELY_DAYS` (7); otherwise it stays
**Possible flood level\*** (dashed outline only). The Alameda tab is staff only from Nov 21, 2026 (no flood level set
there), and San Mateo Creek's tide gauge moved from Alameda to Redwood City the same day (its shoreline tracks Redwood
City more closely). Days the tide table or the NOAA projection already put at the flood level
are unchanged ("Flood level"), and the home page banner and hero still use only the NOAA projection. Basis: this season at
Redwood City (Oct 1 to Nov 21, 2026, `tide_tracker.json`), the tide table plus the past week's average skew surge
predicted each day's highest water 3 to 6 days ahead with a typical miss of 0.3 ft (bias about 0) and a largest miss of
0.6 ft low. Every day estimated 0.5 ft or more above 8.5 ft reached it (1 to 3 days per lead time), against about 70% of
days estimated 0 to 0.5 ft above. One steady El Niño season with the Bay running 1 to 1.5 ft high: recheck the margin
after a storm-driven swing in the offset.

### 4c. Shoreline spots: BCDC Adapting to Rising Tides levels against the NOAA projection (Oct 21, 2026; staff preview, draft)

- **Oct 22: low points from BCDC's shoreline overtopping layer (replaces the flood-area method below).** The flood areas
  include marsh, mudflats and ponds, and cutting them out was too slow and fragile to run on GitHub. The Shoreline tab now
  lists the stretches of shoreline where ART's **shoreline overtopping** lines show the Bay coming over at 12, 24 and 36 in
  above MHHW (`scripts/build_shoreline_lowpoints.py`). BCDC's overtopping layer isn't in an online map service, so the
  build makes the same thing from two that are: SFEI's **San Francisco Bay Shore Inventory** lines for San Mateo County
  (2016, as published in BCDC's RSAP open data "Physical Conditions Vector"; classes Wetland and Channel or Opening left
  out) are checked every 10 m against ART's flooded areas at each level (Caltrans `DEA_BCDC_polygon_SLR`); a point at
  least 3 m inside the flooded area is shoreline the Bay comes over. A GIS export of ART's own overtopping lines,
  `data/shoreline_overtopping.geojson` (WGS84, a `level_in` field), is used instead when it is there. Each low point is the
  shoreline that first overtops at that level (checked every 10 m; a stretch within 15 m of shoreline already overtopped
  lower down belongs to that lower level), stretches within 200 m joined, at least 20 m, in or within 600 m of a San Mateo
  County watershed; columns `length_m`, `max_depth_ft`, `stretches`. The map shows the overtopped stretches as lines
  with a dot, colored by when the tide could reach them. No flood areas, buildings or streets. The rest of this section
  describes the earlier flood-area method, kept for reference (`scripts/build_shoreline_hotspots.py`, not run).

Which places on the Bay shoreline the water would reach, not just how high it is at the gauge.

- **Source:** BCDC's Adapting to Rising Tides (ART) Bay Area Sea Level Rise and Shoreline Analysis Maps (2017; 1 m
  USGS/NOAA lidar from 2010–11, refined with local review; CC-BY), read from Caltrans' public map service
  `DEA_BCDC_polygon_SLR`, one layer per total water level (e.g. "BCDC SLR 2.0 ft (24 in)"). ART's water levels are
  inches above **local MHHW** (sea level rise plus a storm surge, or either alone).
- **Draft list** (`scripts/build_shoreline_hotspots.py`, Actions > Build shoreline hotspots, run by hand): the flooded
  areas at 12, 24 and 36 in above MHHW on San Mateo County's Bay side, pieces within 250 m grouped into one spot,
  at least 0.5 acre, named after its Census city and County watershed. Written to `proposed/shoreline_hotspots.csv`
  (and `data/shoreline_hotspots_candidates.geojson` to check on a map), `include` = review.
- **Normally wet land taken out (Oct 21):** ART floods every low area connected to the Bay, and marsh, mudflats and salt
  ponds are the lowest ground there is (the first draft's top spot was 9,858 acres of Redwood City marsh and ponds at
  12 in). The build now cuts out the SFEI **Baylands Habitat Map 2020** (`Level4` habitat types Shallow and Deep
  Subtidal, Tidal Flat, Tidal Pond/Panne, Intertidal Channel, Tidal Marsh, Other Marsh, Other Open Water, Beach, Dune;
  `WET` in `scripts/shoreline_exposure.py`). **Kept as land:** Non-Aquatic Diked Bayland and Levee. Slivers about 2 m
  wide along the cut are trimmed.
- **Levels (Oct 21):** each level's spots are only the land that floods at that level and not lower, so a 24 in spot
  is the ground the water adds between 12 and 24 in (before, a piece mostly inside a 12 in spot was dropped).
- **What is in each spot (Oct 21):** San Mateo County GIS **building footprints** (a building touching the spot) and
  **street centerlines** (miles inside the spot, longest names listed), both the County's daily exports. A spot with a
  building, at least 25 m of street or an RSAP asset is `developed` = yes; the rest is open land (parks, fields, diked
  baylands). BCDC **Regional Shoreline Adaptation Plan (RSAP)** open data: the "Critical Infrastructure" map (power
  plants and substations, wastewater plants, emergency hospitals, emergency operations centers, and the other layers in
  it) and the transportation / transit maps by the same owner (highways, passenger and freight rail and stations,
  airports, seaports, ferry terminals), found on ArcGIS Online when the build runs; the log lists the layers it used.
  Columns `developed`, `buildings`, `street_mi`, `streets`, `assets`; map features in `data/shoreline_exposure.geojson`,
  marsh and ponds for the map in `data/shoreline_baylands.geojson`. RSAP's own exposure results (2050/2100 scenarios of
  0.8–6.6 ft of sea level rise) aren't used: the Shoreline tab is about the coming month's tides.
- **Review:** staff rename, merge, drop (`include` = no) and sign off rows, then save the list as
  `lookups/shoreline_hotspots.csv`; the page uses that copy once it exists, the draft until then (marked "draft").
- **Shown on the Shoreline tab (`Shoreline.html`, public, marked Draft while it reads the draft list):** each spot's level
  turned into a tide height at Redwood City (MHHW + level, e.g. 12 in = about 8.0 ft), compared with each day's highest
  tide for the next 30 days: the NOAA projection for 2 days, then the tide table, and the tide table plus the recent
  offset (§4b) where that comes sooner. Headline for the next 2 days, counting the spots with buildings or streets
  (open land only mentioned), an interactive map (OpenStreetMap; spots in reach in 2 days red, later this month orange,
  only if the Bay stays high dashed orange, the rest blue; open land faint and dashed; marsh and ponds faint green;
  buildings and streets in a spot once zoomed in; RSAP facilities as rings, highways and rail as dashed lines) and a
  list with the next date and what is in each spot. Plain language; MHHW, NAVD88 and BCDC's method are in "About this map". Never a status or a
  color anywhere else.
- **Limits:** still water, no waves or wind setup; ground as of 2010–11 (newer levees or fills aren't in it); local MHHW
  differs around the Bay, so comparing every spot with Redwood City's "above MHHW" is approximate (the northern
  shoreline sits closer to Alameda's tide); our provisional 8.5 ft level is about 1.5 ft (18 in) above Redwood City's
  MHHW, between ART's 12 and 24 in levels.
- **To review:** start from any hotspot list OneShoreline already trusts; the 0.5 acre and 250 m rules; spot names; a
  kiosk view; which habitat types count as normally wet (diked baylands and managed ponds especially); the 25 m street
  rule; which RSAP layers to show.

### 4d. Bay model at the creek outlets (Oct 29, 2026; staff beta, not reviewed)

Staff page `OutletTides.html` (linked from `staff.html` only). Data: `outlet_tides.json` and `outlet_tides_log.csv` on the
data branch, from `scripts/outlet_tides.py` in the data job (it looks for a new model run every 30 minutes).

- **Outlets:** `lookups/creek_outlets.csv` once staff have reviewed it, otherwise the draft
  `lookups/proposed/creek_outlets.csv` (`include` = no left out; outlets at the same point read once).
- **Model:** NOAA's San Francisco Bay Operational Forecast System (SFBOFS, FVCOM), four runs a day (03, 09, 15, 21 UTC),
  from NOAA's public archive on Amazon (`noaa-nos-ofs-pds`): the 6-hour nowcast and 48-hour forecast, hourly. Only the
  water level (`zeta`) at the chosen mesh points is read, by byte range.
- **Model point:** the nearest mesh point at least 1.6 ft (0.5 m) below the model's datum (so it stays wet at low tide); the
  nearest point of any depth is reported too. Of the 6 nearest such points, the nearest whose water level moves at least
  0.5 ft over the run is used (the first real run, Oct 29, found deep points in closed ponds near Seal, Belmont and Redwood
  Creeks whose level never moved). Points more than about 2 miles (3 km) away are flagged. To be checked on the page's map.
- **Datum:** the model's water level is relative to its own datum (about mean sea level). At San Francisco (9414290),
  Alameda (9414750) and Redwood City (9414523) the offset to NAVD88 is the median of NOAA's projection at the gauge
  (`ofs_water_level`, ft NAVD88) minus the model at the gauge's nearest mesh point; if NOAA's projection isn't
  available, NOAA's published MSL above NAVD88 at the gauge. Each outlet uses the gauges' offsets weighted by
  1 / distance squared. The spread left after the offset is shown as a check.
- **FEMA base flood elevation** (optional, `bfe_navd88_ft` in the outlet list): drawn on that outlet's graph as a reference
  and compared with the model's peak in the table. San Mateo Creek: 10.39 ft NAVD88 (City of San Mateo, Oct 29, 2026).
- **Shoreline low points** (added Oct 29): the Shoreline page's list (`lookups/shoreline_hotspots.csv`, or the draft in
  `lookups/proposed/`) gets the same treatment. The level where the Bay comes over is BCDC ART's (MHHW + 12, 24 or 36 in), with
  MHHW from NOAA's published datums at the three gauges (ft NAVD88), weighted by 1 / distance squared; the page shows the
  model's 48-hour peak minus that level, and the first hour it is reached. (The Shoreline page itself uses Redwood City's
  MHHW for every spot.) Also logged in `outlet_tides_log.csv`.
- **Limits:** a model projection, not a measurement (no gauges at the outlets); no creek flow, waves or wind setup at
  the shoreline; narrow sloughs and channels may be coarser in the model than on the ground. Never sets a status and is
  not on the public pages.
- **Next:** staff review of the outlet points and model points; compare the log with high tides and storms for a few
  weeks; then decide whether any creek page uses it (Colma and San Bruno first, which share an outlet).

### 4e. Tide tracker for the water year (Oct 29, 2026; staff page, beta)

Staff page `TideTracker.html` (from `staff.html`), data `tide_tracker.json` (and the history in `tide_tracker_history.json`)
on the data branch, from `scripts/tide_tracker.py` in the data job, hourly. Gauges: Redwood City, Alameda, San Francisco
and Monterey (all ft NAVD88).

- **Season:** the water year (Oct 1 to Sep 30). Each day from NOAA's 6-minute measured water level and tide table: the
  highest water and time, the tide table's highest, measured minus tide table (the non-tidal residual: day average and largest),
  the skew surge (each predicted high tide's measured peak within 3 hours, minus the predicted high) and minutes at
  or above each level.
- **Levels:** MHHW from NOAA's datums; NOAA's derived minor high tide flooding level, MHHW + 0.5 m + 0.04 x the great
  diurnal range (Sweet et al. 2018, the national threshold in NOAA's high tide flooding reports; about 9.0 ft at
  Redwood City, 8.3 ft at Alameda); staff levels in `lookups/tide_tracker_levels.csv` (Redwood City 1-year tide 8.3 and
  flood level 8.5; Monterey 1-year tide 6.87, provisional).
- **History:** NOAA's high/low water record (each day's highest high water), as far back as NOAA gives it in NAVD88,
  fetched a few years per run. Ranks use every year with 80% of the month (or the season so far); "usual" counts and the
  usual range by date (10th-90th percentile, +/- 3 days) use the last 19 complete water years.
- **Forward-only logs:** NOAA's projection of each day's highest water as of the last run before the day began, compared
  with what was measured; National Weather Service coastal flood products for San Mateo County.
- **El Nino** (Oct 30): NOAA CPC's Oceanic Nino Index (`oni.ascii.txt`), read once a day. Each water year is labeled by
  its winter (DJF) value: El Nino at +0.5 or more (weak; moderate from 1.0, strong 1.5, very strong 2.0), La Nina at -0.5
  or less. The history page (`TideHistory.html`) shades those years on the yearly graphs, labels the highest days, and
  compares each group of years with the gauge's own straight-line trend.
- **Tracking against the record** (Oct 30): for each past water year with 80% of the same dates (Oct 1 to today) and of the
  whole year, days at each level by this date and in the whole year, and the highest by this date and in all. The tracker
  ranks this year by this date and adds the days that came after this date in past years ("likely by Sep 30": average and
  10th-90th percentile; also only the moderate or stronger El Nino years, winter index +1.0 or more).
- **Return periods (Oct 30):** the SF Bay Tidal Datums and Extreme Tides Study (AECOM for BCDC, 2016) 1- to 500-year still
  water levels at the study point nearest each Bay gauge, read monthly by the data job from BCDC's FEMA_AECOM_tidaldatums2016
  service (staff can set them instead in `lookups/extreme_tides.csv`: station, return_years, level_ft, source). A water level's
  return period is interpolated on the log of the return period. Each month's peak is recorded with its return period when
  the month ends and then kept (the tracker's "Month closeout"). The study levels are for the Bay around 2015; the history
  page's return-level graph shows each gauge's annual highs (raised to today's sea level) against them.


**Nov 10, 2026 changes (staff):**
- **Offset measured at high tide** (`BAY_OFFSET_AT_HIGH_TIDE` = 1): each day's highest measured water minus that day's highest tide-table high tide, averaged over the window, instead of the whole-day average. The estimate adds the offset to high tides, and this fall at Redwood City the high-tide figure ran about 0.1 ft above the whole-day one (Oct 1 to Nov 10: 1.12 vs 1.05 ft on days with a 7.2 ft or higher tide table).
- **Close to the flood level** (`TIDE_NEAR_FT` = 0.3 ft): coming days whose projection, estimate or tide table comes within 0.3 ft below 8.5 ft get a solid orange ring and a line above the flood-level list. It marks the start of a high-tide stretch, as NWS frames it, without calling flooding.
- **NOAA projection corrected by its record** (`PROJ_BIAS_CORRECT`, `PROJ_BIAS_MAX_FT` 0.75, `PROJ_BIAS_DAYS` 14): each day's projected highest water (made the evening before) against what was measured. Oct 31 to Nov 9, 2026: Redwood City +0.57 ft, Alameda +0.43, San Francisco +0.37 (projection high), Monterey -0.90 (low, beyond the limit, so the coast page doesn't use the projection).
- Why our flood-level start date can trail NWS's: on Nov 20, 2026 the Redwood City tide table high is 6.64 ft NAVD88, 1.86 ft below 8.5 ft; the Bay ran at most 1.45 ft above the tide table at high tide this season. NWS's own thresholds and gauges, not our offset, explain most of the gap.
### 4f. San Bruno Creek's tide: three gauges weighted by distance, and its flood threshold (Nov 21, 2026; provisional)

No NOAA gauge sits at San Bruno. San Bruno Creek's flood threshold for the tide was worked out from the three nearest
gauges, so the San Bruno outlook (kiosk Outlook tab, staff) and the San Bruno tide graph on the Rain forecast page
blend the same three, **weighted by distance** (1 / distance from the First Avenue gauge, 37.6227, −122.4067):

| Gauge | Distance | Weight (`settings.csv`) | MHHW (ft NAVD88) | Jan 3, 2026 measured peak |
|---|---|---|---|---|
| San Francisco 9414290 | 21.1 km | 0.32 (`SB_TIDE_W_SF`) | 5.90 | 8.44 at 10:24 AM |
| Alameda 9414750 | 19.1 km | 0.36 (`SB_TIDE_W_ALA`) | 6.37 | 8.97 at 10:54 AM |
| Redwood City 9414523 | 21.5 km | 0.32 (`SB_TIDE_W_RWC`) | 7.02 | 9.72 at 11:36 AM |

The gauges are blended **time by time**, not peak by peak: each gauge peaks at a different time, so averaging the three
peaks (9.03 ft) runs higher than the water at any one moment. Blended time by time, the measured tides on Jan 3, 2026
(last January's King Tide) peak at **8.93 ft at 11:00 AM**, matching the 8.9 ft flood threshold. Even weights give the
same; a two-gauge blend of Alameda and Redwood City cannot (it never goes below Alameda's 8.97, and 50/50 gives 9.30).
The weights are scaled to add up to 1.

The blend covers the tide table, the measured tide, the NOAA projection (only where all three gauges have one), the
estimate after it (each gauge's table plus its recent offset, easing, §4b; a gauge without an offset yet is left out and
the others' shares scaled up) and MHHW (0.32 × 5.90 + 0.36 × 6.37 + 0.32 × 7.02 = **6.43 ft NAVD88**). High tides are
paired with the other gauges' nearest highs (within 2.5 hours). San Francisco's MHHW is from NOAA's datums (epoch
1983–2001, metadata API, checked Nov 21, 2026: MHHW 11.82 and NAVD88 5.92 ft above station datum); the same check
confirmed Alameda's 6.37. Its recent offset comes from `tide_offset.json`, which picks the gauge up from
`tide_stations.csv` on the data job's next run.

| Level | ft NAVD88 | Basis | Setting | Status |
|---|---|---|---|---|
| **Flood threshold** | 8.9 | Peak of last January's King Tide at San Bruno, from the San Francisco, Alameda and Redwood City gauges weighted by distance (staff, Nov 21, 2026; reproduced above). San Bruno's creek flood levels are based on it | `TIDE_FLOOD_FT_SB` | **Provisional** |
| **Max tide** | 9.8 | SFO Shoreline Protection Program study; equals the highest tide on record in the area (1983) | `TIDE_MAX_FT_SB` | Reference only (no color or alert) |

**Public wording (Nov 21, 2026):** on the kiosk, Creeks page and Rain forecast page this level is called a **flood-risk
tide**: the high tide at which a storm of 5-year size or smaller can flood the creek (combined rain and tide flooding).
Settings and code keep the name flood threshold (`TIDE_FLOOD_FT_SB`; display text `sb_tide_threshold`).

On the outlook, a high tide is dark purple when its expected height reaches the flood threshold: the measured peak for
highs already past, then the NOAA projection, then the estimate (table + offset), else the tide table. Flood-size rain
during one is outlined. The tide graphs draw it as "Flood-risk tide 8.9 ft". The tide table alone rarely reaches 8.9; most
flood-threshold tides come from the Bay running above the table.

Where it shows (Nov 21, 2026): every San Bruno Creek tide view, labeled "San Bruno blended" with a note that no NOAA
gauge sits at San Bruno: the Creeks page (graph, tide tile, sources note), the kiosk Live conditions tab and its About
text (the public San Bruno screen), the kiosk Creeks tab and Outlook tab (staff), and the Rain forecast page. Pages use
the station id `sb` for it (lookups.js `LK.station("sb")`, `LK.tideId`, `LK.sbCompose`). `creeks.csv` keeps Alameda
(9414750) as San Bruno's `tide_station` because the data job needs a single NOAA gauge there; it uses no tide for San
Bruno (no tide-gated rain trigger), except the Storm Tracker's "storms above the average high tide" count, which is
still Alameda's. If any gauge's measured tide is missing, the blended measured line has a gap rather than a two-gauge
stand-in.

## 5. Page logic settings — `settings.csv`

| Setting | Value | Basis | Status | Checked by / on |
|---|---|---|---|---|
| Rapidly rising: rise | 0.5 ft in 60 min by default; per gauge in `creek_gauges.csv` `rise_ft` (0.25–1.0 ft, or off); on UTC times; confirmed by the previous reading rising at least half as much (on-change gauges after a quiet spell: by the next report; hourly readings can't be confirmed); comparison reading no more than 15 min late (12 h for on-change gauges); holds 30 min; newest reading < 90 min old | Tested against USGS 2007–2026 and OneRain Oct 2019–2026: [RISING_FAST_BASIS.md](RISING_FAST_BASIS.md) | **Calibrated, not yet signed off** (Pilarcitos above Stone Dam, Pescadero 41151: provisional; Colma, Atherton Alameda, Green Hills: default, not enough record yet) | |
| Rapidly rising: tidal gauges | only after ≥ 0.10 in rain in 3 hr (San Bruno at First Avenue and Colma at Orange Memorial Park, `tidal = yes`) | Stops every high tide from counting as a rapid rise; storm backwater not yet measured (RISING_FAST_BASIS.md §7) | **Provisional** | |
| Rapidly rising: time to next level | shown if within 3 hr; not shown while the alert is only being held (the rise may have stopped) | Working choice | Provisional | |
| Gauge offline | 12 hr silent (gauges that report on change), 3 hr (scheduled gauges) | On-change gauges can be silent for hours when the level is steady; set to avoid false "offline" | Working choice, review | |
| Creek data delayed | 30 min | Data job runs every 5 min; 30 min = several missed runs | Working choice | |
| Map site not reporting / old reading / data late | 24 hr / 3 hr / 45 min | Map data refreshes every 15 min | Working choice | |
| High tide flood level (red), Redwood City | 8.5 ft NAVD88 (`TIDE_RED_FT_RWC`) | Staff working level ("about 8.5 and we're in the red", Oct 2026). Just under the highest astronomical tide (8.53), so the tide table alone almost never reaches it: red mostly means storms or ocean conditions (such as El Niño) are pushing a high tide up. Above MHHW (7.02) and below this = blue, "higher than usual" (information, not a hazard color: MHHW is a tidal reference, not a flood level; Oct 15) | **Provisional** — confirm against known flooding (low points, past events); NOAA's derived minor flood threshold here is 9.0 ft NAVD88 (FYI in §4) | |
| King Tide (label only; **dropped Oct 24, 2026**, now the 1-year tide in the calendar footnote) | A day whose tide-table high tide at Redwood City reaches **8.3 ft NAVD88** (`KING_TIDE_FT_RWC`), the **1-year tide** | Staff were told to use the 1-year tidal condition for "King Tide" (Oct 16). 8.3 ft NAVD88 = the 1-year (100% annual chance) extreme tide at the Redwood City shoreline points in the 760s of the *San Francisco Bay Tidal Datums and Extreme Tides Study* (AECOM for BCDC, 2016, Appendix B); same datum as the pages, so no conversion. Tide table only, so stars are known months ahead. 2026-27 season (NOAA tide table, ft NAVD88): Nov 25 (8.36), Dec 23 (8.40), Dec 24 (8.43); Nov 24 (8.28) and Jan 22 (8.29) just miss. Replaces "highest tide of the month in Nov, Dec and Jan" (Oct 15–16). Gives no color or alert by itself (8.3 is above MHHW, so these days are blue; red only at 8.5) | Working choice — confirm which 760s point (or average) represents the gauge | |
| King Tide, Coastside (label only; **dropped Oct 24, 2026**, footnote only) | A day whose tide-table high tide at Monterey 9413450 reaches **6.87 ft NAVD88** (`KING_TIDE_FT_MRY`), the 1-year tide (99% annual chance) | Given by OneShoreline staff (Oct 16) for the Coastside Tides page. Monterey is the nearest NOAA gauge with live readings on the open coast south of San Francisco; tides along the San Mateo coast are close to it, but waves (not included) add to the water level at the shore. No coastside flood level (red) yet | **Provisional** — record the source and confirm the gauge choice (Monterey vs San Francisco 9414290 or Half Moon Bay predictions 9414131) | |
| NOAA projection | next 48 hr (`TIDE_EXPECTED_HOURS`); "NOAA projects about X ft higher/lower than the tide table" on a King Tide day when ≥ 0.25 ft from the tide table (`TIDE_WEATHER_NOTE_FT`) | NOAA model reaches about 2 days | Working choice | |
| NOAA model forecast used | download < 12 hr old and reaching ≥ 6 hr ahead | Model runs 4×/day; older or shorter runs are dropped and the pages fall back to predictions | Working choice | |
| "Higher than predicted" called out | ≥ 0.2 ft (red at ≥ 0.5 ft); average of the last 4 high tides | Working threshold so small differences aren't called out | Working choice, review | |

## 6. Wording — `display_text.csv`

| Item | Status | Checked by / on |
|---|---|---|
| Disclaimer (full and short) | Existing OneShoreline text | |
| SMC Alert note ("This site does not send alerts…") | **Confirm with San Mateo County** that nothing in OneRain or FEWS sends SMC Alert automatically | |
| 911 lines | | |
| Tide explanations (MHHW definition, NOAA forecast note, causes incl. El Niño) | | |
| Creek status words | Pages use different words today (e.g. "Rain trigger" vs "Flooding likely (rain)", "Offline" vs "Gauge offline", "Delayed" vs "Data delayed"); decide whether to make them match | |
| Creek status layer wording (plain-language pass, Oct 14) | Rain levels now Heavy / Very heavy / **Intense** (was Severe, an NWS word); "Light or none" when not raining hard; feet and ft/hr moved under "See the numbers"; "How to read this page" panel. **Open: the level names Flood Monitoring / Watch / Warning match NWS alert names; decide with DEM whether to rename them on public pages** | |
| Contact details and links | | |

## 7. Gauge mapping — `creek_gauges.csv`

Each gauge's OneRain ids were copied from its OneRain sensor page in October 2026. Check that each row points to
the intended sensor (open the link from the creek page's "thresholds & notes" or the sensor map) and that
`reports` (on change / interval) matches how the gauge logs. Checked by / on: ______

`tidal` (yes / no / blank = to confirm): whether the creek at the gauge rises and falls with the Bay tide. Yes: San Bruno at
First Avenue; Colma at Orange Memorial Park (Summer, OneShoreline, Oct 16, 2026). A tidal gauge counts as rapidly rising only
after rain (§5), and its creek card adds the rising-tide line when the next high tide is near and the status is Stay alert or
higher; a tidal creek at Heavy rain with a rising tide is Stay alert (§10).

## 8. Rain frequency (creek status layer, in development) — `rain_frequency.csv`

Answers the open item in §2: rain levels for every creek, not just Belmont's triggers.

- **Source:** NOAA Atlas 14, Volume 6, Version 2, point precipitation frequency estimates, depth in inches,
  **partial-duration series**, at each rain gauge's coordinates. Pulled 2026-10-13 with `scripts/fetch_atlas14.py`.
- **Why at the gauge:** Atlas 14 values are point estimates, so a gauge's rain compares like-for-like with the
  estimate at that same point.
- **Durations:** 15, 30, 60 min; 2, 3, 6, 12, 24, 48 hr. Rolling totals are checked at every duration; the most
  extreme sets the level.
- **Levels:** Heavy ≥ 1-year storm (≈63% chance in any year) · Very heavy ≥ 2-year (≈39%) · Severe ≥ 5-year (≈18%).
  Chance in any year = annual exceedance probability, 1 − e^(−1/ARI).
- **Confirmation:** Severe needs a second linked gauge at Very heavy or above (`RAIN_SEVERE_CONFIRM_GAUGES`). A creek
  with only one working rain gauge can reach Severe on that gauge alone; the staff view says so (decided Oct 14).
- **Which readings count:** rain gauges report every 1–12 hours in dry weather and on each tip when it rains, so a
  gauge counts as working if it has reported within `GAUGE_QUIET_HOURS` (12 h, as for creek gauges). A gauge that is
  silent while others on the same creek record rain will be flagged separately (`RAIN_SILENT_MIN`, proposed).
- **Hillside gauges:** `role = supporting` in `creek_gauges.csv` counts a rain gauge toward the creek's rain level
  only; it doesn't appear in the rain tables or graphs. Pairings go live after staff check them against watershed maps.
- **Status:** From source, not yet signed off. **Provisional** cutoffs until backtested against past storms.
- **Spot-checked:** Atherton 41107 1-hr 2-year 0.58 in, 24-hr 100-year 5.99 in, matching NOAA's site.
- **Limits:** rainfall frequency isn't flood frequency (wet ground, tides and blockages change the response);
  Atlas 14 doesn't reflect recent climate trends (replace with Atlas 15 when it's published for California);
  NOAA's 90% confidence bounds aren't included.

## 9. More creeks and gauge pairings (in development) — `proposed/creeks.csv`, `proposed/creek_gauges.csv`

- 10 more creeks, using the stream gauges they already have (OneRain and USGS) and nearby rain gauges.
- Rain gauges were paired from coordinates (straight-line distance and direction), favoring gauges **upslope in
  the creek's own watershed**. They haven't been checked against watershed boundaries.
- `role`: primary / supporting; `confidence`: good / fair / weak; open questions are in `open_items`.
- **Tidal creeks (per staff):** Colma, San Bruno, Green Hills (drains to Highline Canal), San Mateo,
  San Francisquito, Redwood. Whether each *gauge* reads the tide still needs confirming (`tidal = confirm`).
- **Coverage gaps:** San Bruno and Green Hills have no upslope rain gauge; lower Pilarcitos has none; Pescadero's
  hillside gauges are 5–8 miles away; Butano has none in its upper watershed.
- **San Mateo Creek:** below Crystal Springs, flow is mostly reservoir releases (SFPUC). USGS 11162753 measures flow
  below the dam (and picks up I-280 runoff); USGS 11162750 is reservoir level; the reservoir spills at 294.6 ft.
- **In preview (Oct 14):** San Francisquito, San Mateo, Green Hills, Pilarcitos, San Gregorio and Pescadero are in the
  live files with `preview_only = yes` (staff preview only), using the gauges that can be read now. Their OneRain ids were
  pre-filled from OneRain's public site list and their gauge notes say what to check. Redwood, Bear, Los Trancos and
  stay in `proposed/` until their stage gauges are public on OneRain. Butano went live on Oct 20, 2026 as a preview creek, reading OneRain's public backup sensors near Cloverdale Road and the USGS gauge beside them (11162540); its Pescadero Road gauge (41153) and Pescadero Town Ridge rain (PCCC1) stay in `proposed/`.
- **Rising fast on these creeks** uses per-gauge values from the USGS record ([RISING_FAST_BASIS.md](RISING_FAST_BASIS.md)).
  Below dams (Pilarcitos below Stone Dam and the spillway, San Mateo below Crystal Springs) a fast rise is a release
  or spill: "happening now", with little or no lead time. It is off below Stone Dam.

## 10. Creek status (in development) — `proposed/display_text.csv`, `proposed/settings.csv`

**Public pages, Nov 8, 2026 (staff):** `CREEK_PUBLIC_LEVELS_ONLY` = 1 limits the public status to the four dashboard creeks, from flood levels and OneRain's rain triggers only: Flooding likely = Warning or a level-3 trigger; Be ready = Watch or a level-2 trigger; Stay alert = Monitoring or a level-1 trigger; Not reporting = no working creek gauge and no trigger; otherwise No alerts. The rain-level and rising-fast rules below apply only in the staff view (`?preview=1`) until they are signed off. The other creeks show readings only.

One plain status per card, worst first:

| Status | When |
|---|---|
| Flooding likely | Flood Warning (level 3+) or a level-3 rain trigger |
| Be ready | Flood Watch; or, on a creek without flood levels, rising fast or severe rain* |
| Stay alert | Flood Monitoring; very heavy rain; severe rain or rising fast on a creek still at Normal; heavy rain + rising tide on a tidal creek |
| Offline / Data delayed | as today (`status_offline`, `status_delayed`) |
| No alerts | otherwise |

\* **Policy decision:** this lets rain and rate of rise alone put a creek without flood levels at "Be ready",
which makes those cards advisory rather than informational. Switch: `BE_READY_FROM_RAIN` (1 = yes, 0 = Stay alert only).

Flood levels always take priority; rain and rate of rise never lower a status. Run the layer **staff-only first**
(silent mode for the first storms) before the public sees it.

How it runs (Oct 14): the data job works out each creek's status every run and writes it into `creeks.json`
with reason codes; the pages turn the codes into the words in `display_text.csv`. The job reads the NOAA tide
itself (measured if within the hour, else predicted) for the rising-tide line and for rain + tide triggers. If the
tide can't be read, a rain + tide trigger counts as not met and the staff view says so. Every status change is
appended to `status_log.csv` on the data branch for review after each storm. A quiet creek reads **No alerts**
(decided Oct 14). A rain gauge counts as "no recent data" only when it is silent for `RAIN_SILENT_MIN` while another
gauge on the creek records Heavy rain or more.

## 11. Rapidly rising: calibration

Done Oct 15, 2026; see [RISING_FAST_BASIS.md](RISING_FAST_BASIS.md) for the rule, the data, the per-gauge results
and the choices made. It also records which parts of the earlier plan (fitted slope, 99th-percentile threshold,
minimum stage, tide subtraction) were not used, and why. Rerun `scripts/evaluate_rising_fast.py` after each winter.

## 12. Storms at each creek (storm tracker) — `settings.csv` `STORM_*`, `scripts/storm_tracker.py`

Added Oct 31, 2026 (Summer: live capture in this repo; the OneRain archive fills in earlier seasons with the **same rules**).
Shown on the staff page `StormTracker.html`; nothing public. Provisional: tune after the first few storms.

- **Wet hour:** any of the creek's rain gauges (its own and its supporting gauges in `creek_gauges.csv`) has at least
  `STORM_WET_IN` (0.01 in) in the clock hour. A report at 10:00 is the rain of 9:00–10:00.
- **Storm:** wet hours less than `STORM_DRY_HOURS` (6) apart are one storm, from its first wet hour to its last. It counts
  when one of the creek's gauges has at least `STORM_MIN_IN` (0.10 in) in it. A storm spanning two creeks is one storm at
  each (each creek has its own gauges).
- **Rain at each gauge:** total; the largest amount in any 1, 3, 6, 12 and 24 consecutive hours (from hourly sums); the
  largest 15- and 30-minute totals (sampled from the data job's rolling totals every run while the storm is open; a
  backfill from raw readings can compute them directly). Each rated against NOAA Atlas 14 at that gauge (§8): level
  1–3 = Heavy / Very heavy / Intense, plus a rough storm size in years (log-log between Atlas 14 values). The storm's rain
  level is the highest at any of its gauges.
- **Creek response:** each creek level gauge's highest hourly reading from the storm's start to `STORM_RESPONSE_HOURS`
  (12) after its last wet hour; when it came; hours whose highest reading reached each flood level (§1); the highest
  level reached. Lag: from the wettest hour at the creek's own (not supporting) gauge to the peak, given only when the creek
  rose at least 0.1 ft and peaked after that hour. Tidal gauges also move with the tide.
- **Closed:** `STORM_DRY_HOURS` + `STORM_RESPONSE_HOURS` after the last wet hour with no new rain joining it; then kept
  as it is. Also kept: the highest creek status during the storm, rising fast seen, gauges that went quiet.
- **Season:** water year from Oct 1. Rain per gauge per day, each level gauge's highest reading per day, each creek's
  highest status per day, and each gauge's share of data runs when it had reported recently.
- **For the archive backfill:** produce `storms` entries in the same shape as `storm_tracker.json` (one per creek per
  storm, with `rain[].peaks`, `levels[]`, `series`), and day totals for `days.rain` / `days.level`; the live job keeps any
  storm already in the list.

**Tide during each storm (2026-11-14).** Each storm also records the tide at the creek's NOAA gauge (`creeks.csv` tide
station; the coast creeks, which have none, use Monterey 9413450), read hourly by the storm tracker itself: the measured
water on each hour and the tide table. Per storm: the highest water and when, the table then, the difference (the storm
push: wind, low pressure, the ocean running high), the largest and average push, height above MHHW, hours at or above
each Tide Tracker level (MHHW, the 1-year tide, the flood level, NOAA minor flooding), and the creek's peak against the
nearest high tide (+ = after). The season table counts storms with the water above MHHW. NOAA is read at most every 55
minutes; if it can't be read the storm is still recorded, without tide. The first read goes back 5 days, and a closed
storm without tide numbers gets them (marked `added_later`) once the record covers it, so the Nov 13, 2026 storms have
theirs; storms before about Nov 9, 2026 have none.

## Data sources

| Data | Source | How the pages get it | Refresh |
|---|---|---|---|
| Creek stage and rain | OneShoreline Early Warning System (OneRain), public sensor pages | GitHub Action (`.github/workflows/onerain.yml`) reads them and publishes `creeks.json` on the repo's `data` branch | every 5 min |
| All public monitoring sites (sensor map) | OneRain public site pages | same Action, `sites.json` | every 15 min |
| Bay tide: measured, predicted | NOAA Tides & Currents (CO-OPS) API, products `water_level` and `predictions`, `datum=NAVD`, local time | read by each page in the browser | 6 min / hourly |
| Bay tide: NOAA model forecast | NOAA CO-OPS API product `ofs_water_level` (San Francisco Bay Operational Forecast System), `datum=NAVD` | read by each page | hourly (model runs 4×/day) |
| NWS alerts | api.weather.gov active alerts, San Mateo County (SAME 006081) | read by each page | 3 min |
| NWS forecast notes on tides | api.weather.gov Area Forecast Discussion, office MTR (San Francisco Bay Area) | kiosk and Tides page | 30 min |
| King Tide days, high tide calendar | NOAA Tides & Currents tide table (high/low predictions) at Redwood City 9414523, 6 months ahead, ft NAVD88, against the 1-year tide (`KING_TIDE_FT_RWC`, from the SF Bay Tidal Datums and Extreme Tides Study, 2016); and the model's expected height (`ofs_water_level`) | `tide_season.js`, read by the kiosk and Tides page | twice a day / hourly |
| Tide datums | NOAA Tides & Currents datums pages for each station | entered in `tide_stations.csv` | when NOAA updates the epoch |
| Rain frequency | NOAA HDSC Precipitation Frequency Data Server, Atlas 14 Vol. 6 v2 (hdsc.nws.noaa.gov/pfds) | `scripts/fetch_atlas14.py` → `rain_frequency.csv` | once; again when Atlas 15 is published |
| USGS stream gauges | USGS Water Data API (`api.waterdata.usgs.gov`) and WaterServices (`waterservices.usgs.gov`, retiring late 2026/early 2027) | live: data job; history: `scripts/fetch_usgs.py` (workflow **USGS history pull**) | 15 min |
| OneRain history (calibration) | OneRain public sensor pages, custom date range | archive repo workflow **OneRain history pull** (`scripts/pull_onerain_history.py`) | on demand |
| Crystal Springs releases | SFPUC Peninsula Reservoir Wet Weather Operations (sfpuc.gov/PeninsulaReservoirWetWeather) | reference | as published |
| Waves off the coast | NOAA NDBC buoys 46012 (Half Moon Bay) and 46026 (San Francisco), `ndbc.noaa.gov/data/realtime2/{id}.txt`; NWS Coastal Waters Forecast, office MTR, zone PZZ545 (Point Reyes to Pigeon Point, out 10 nm), api.weather.gov | data job, `scripts/waves.py` → `waves.json` on the `data` branch; Coastside Tides page Waves section; Coast card "Big waves forecast" at `WAVES_BIG_FT` | 30 min |
| Evacuation orders | Genasys Protect (protect.genasys.com), per San Mateo County DEM | link only (proposed) | live |

### Waves (2026-11-10)

NOAA's tide table and the NOAA projection are still water: they leave waves out, so a 20–40 ft surf event can be under
way with nothing on the tide pages. `scripts/waves.py` adds two official sources: the Half Moon Bay buoy (measured
significant wave height, period, direction) and the NWS Coastal Waters Forecast for the waters off San Mateo County
(each period's text as written, with the largest seas or swell height in it). Both are offshore heights; breakers at the
beach can be larger. NWS High Surf, Beach Hazards, sneaker wave and rip current products still show on the Coast card as
alerts. `WAVES_BIG_FT` (15 ft, provisional, staff to confirm with NWS/DEM) only adds a "forecast" line to the Coast card;
it never raises an alert level. The USGS/NOAA Total Water Level and Coastal Change forecast (runup at the beach) would be
the better source, but it covers the Atlantic and Gulf coasts only so far; check again when the Pacific coast is added.

### Coast tide status during NWS surf products (2026-11-13)

On the open coast the waves, not the tide, decide how far the water reaches, so the Coastside tide status never shows a
green "Normal" alone while NWS has a High Surf Warning or Advisory, a Beach Hazards Statement or a sneaker wave product
for the San Mateo coast (zone CAZ509). The tide's own numbers are unchanged; the card takes the product's level (a
statement counts as watch), the headline names the product and its end time, and the Coastside day cards inside it get a
"High surf" / "Beach hazards" tag. Rip Current Statements alone don't change it (they are about swimming). Our own wave
forecast (`WAVES_BIG_FT`) never raises the level: only NWS products do.

### Water reach at reference beaches (experimental, staff view only, 2026-11-11)

No agency publishes a tide + waves water level forecast for the San Mateo coast (the USGS/NOAA Total Water Level and
Coastal Change forecast covers the Atlantic and Gulf). `scripts/waves.py` makes a rough one the same way, for the beaches
in `runup_beaches.csv` (Linda Mar, Esplanade Beach, Surfer's Beach to start):

- **Still water:** NOAA San Francisco 9414290 (the nearest gauge with NAVD88): the NOAA projection while it runs (about 2
  days), then the tide table plus the last 7 days' average of measured minus table.
- **Runup:** R2%, the height reached by 2% of waves (Stockdon et al. 2006, eq. 19; the dissipative form when the
  Iribarren number is below 0.3), from the offshore wave height (times the beach's `wave_factor`), the peak period and
  the foreshore `slope`. Forecast waves: the NWS forecast grid offshore of each beach (hourly), or the Coastal Waters
  Forecast's "Wave Detail" swells if the grid can't be read. Hindcast: the Half Moon Bay buoy (46012).
- **Reach = still water + runup**, ft NAVD88, hourly; each day's peak shown on Coastside Tides with `?preview=1`.

Limits: the slopes are placeholders (0.05) until surveyed, and winter storms change them; the formula is for sand beaches
(rough at Esplanade's bluff and armor); San Francisco's tide is 15–35 km away; wave direction, refraction and sheltering
are only in `wave_factor`. For checking, the job keeps each day's peak as estimated the day before (`fc1`) and from the
buoy and measured tide (`hind`) for 150 days; the real test is photos and reports of where the water reached. Not for the
public until it has been checked against a winter of big-wave days and the slopes are surveyed.

## Sign-off checklist for the creek status layer (§8–11)

- [ ] Confirm each assumed rain gauge has a working rain sensor (`open_items`: 41101–41107, 41201, 41200, 41151–41153)
- [ ] Review pairings against watershed maps, especially whether Pulgas is in the Belmont Creek watershed
- [ ] Confirm which proposed stage gauges read the tide (`tidal = confirm`)
- [ ] Accept or plan for the coverage gaps (§9)
- [ ] Spot-check two or three gauges in `rain_frequency.csv` against NOAA's site
- [ ] Confirm the 1/2/5-year cutoffs after backtesting past storms
- [ ] Decide the policy switch `BE_READY_FROM_RAIN`
- [ ] Review the per-gauge rapidly-rising values and rule in RISING_FAST_BASIS.md (proposed Oct 15) and sign off
- [ ] Communications and DEM approve `proposed/display_text.csv`; order translations
- [ ] Get a Genasys Protect link centered on San Mateo County
- [ ] Run staff-only through the first storms before going public
- [ ] **Check the tide flood level (8.5 ft NAVD88, provisional) at this winter's King Tides** (Nov 25, Dec 23–24; tide table 8.36–8.43 ft): at high tide, photograph or note where water reaches at known low spots near Redwood City (Bay trail, marsh edges, low roads and parking lots) and note the Redwood City gauge reading at that time. If there is some Bay-edge overtopping at about 8.4 ft, 8.5 is about right and "provisional" can come off; if water stays well inside the shoreline, raise it; if low areas are already wet, lower it. The 1-year tide (8.3) is only 0.2 ft below 8.5, so the page will turn red about every winter when a storm lands on a King Tide: confirm that matches real flooding.

## Sign-off log

| Date | Who | What was checked / changed | Files |
|---|---|---|---|
| Oct 16, 2026 | Summer (OneShoreline) | Creek status layer made public on the home page, Creeks page and kiosk (`STATUS_PUBLIC` = 1; set 0 to return to staff-only). Creeks other than Colma, San Bruno, Belmont and Atherton carry a "Methodology under review" tag. The checklist items above are still open | settings.csv, display_text.csv, creek_status.js |
| Oct 16, 2026 | Summer (OneShoreline) | Colma Creek at Orange Memorial Park is tidal (`col_stage` `tidal` no → yes). Its rapidly-rising check now needs ≥ 0.10 in rain in 3 hr, Heavy rain + a rising tide at Alameda makes it Stay alert, and its card adds the rising-tide line. The dry-weather check (Oct 12–14) saw ≤ 0.04 ft of tidal movement; storm-time backwater is still to be measured. | `creek_gauges.csv`, `gauge_facts.csv` |
| Nov 21, 2026 | Summer (OneShoreline) | San Bruno Creek tide: San Francisco, Alameda and Redwood City weighted by distance (`SB_TIDE_W_SF` 0.32, `_ALA` 0.36, `_RWC` 0.32), checked against Jan 3, 2026 (8.93 ft); on the San Bruno outlook and Rain forecast page. Flood threshold 8.9 ft NAVD88 (`TIDE_FLOOD_FT_SB`, provisional, last January's King Tide) replaces the king-tide line there; max tide 9.8 ft (`TIDE_MAX_FT_SB`, reference). San Francisco 9414290 added to tide_stations.csv (MHHW 5.90). §4f | settings.csv, tide_stations.csv, lookups.js, tide_season.js, ShorelineKiosk.html, RainForecast.html |
| | | | |
