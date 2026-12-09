# lookups/ — the settings staff check and update

Everything the FEWS pages show that someone at OneShoreline should check, sign off on, or update lives in this
folder as a plain table (CSV). You don't need to touch any page code to change these.

| File | What's in it | Read by | When a change shows up |
|---|---|---|---|
| `creeks.csv` | The four dashboard creeks: names, intro and note text, which NOAA tide station, which rain totals (minutes) to show, an optional running-rain graph (none since Oct 22; Belmont's 4-hour graph was dropped) | data job → `creeks.json` → kiosk, home page, Creeks page | next data run (about 5 min) |
| `creek_gauges.csv` | Each creek's stage and rain gauges, mapped to their OneRain sensors; how each stage gauge reports; whether it is tidal | data job | next data run |
| `gauge_outages.csv` | Creek gauges taken out of service (damaged, being repaired): one row per gauge, `gauge` = its key in `creek_gauges.csv` (e.g. `bel_stage`), `out_since`, a short public `note` (shown on the pages after "Out of service"). While a gauge is listed its readings are not published, so a damaged sensor can't show a false level or set off a false alert; the creek's status comes from rain alone, and the pages, home page and kiosk say "Out of service" with the note. Delete the row when the gauge is fixed. | data job → `creeks.json` → all pages and the kiosk | next data run (about 5 min) |
| `thresholds.csv` | Flood thresholds (Monitoring / Watch / Warning, ft) for every stage gauge, and rain triggers (in, with minutes and tide level) | data job (also colors the sensor map) | next data run |
| `runup_beaches.csv` | Experimental (staff view only): reference beaches for the tide + wave runup estimate: location, foreshore slope, wave factor, the height that matters | the data job (`scripts/waves.py`) | next data run (every 30 min) |
| `tide_stations.csv` | NOAA tide stations: MHHW (ft NAVD88) and the MLLW-to-NAVD88 difference | pages directly, and the data job | pages: within about 10 min |
| `settings.csv` | Numbers behind the page logic: the rapidly-rising rule, when a gauge counts as offline or data as delayed, when the NOAA forecast is used, when "higher than predicted" is called out, flood reports (`REPORTS_*`) | pages directly (`REPORTS_*` also the data job) | within about 10 min (the kiosk re-reads every 30 min) |
| `display_text.csv` | Wording: disclaimer, 911 line, SMC Alert note, tide explanations, status words on the creek cards, contact details and links, the Report page and flood report labels (`report_*`, `url_report_form`: blank = reporting not open) | pages directly | within about 10 min (kiosk: 30 min) |
| `spanish.csv` | **The Spanish wording of the public pages**: one English phrase per row and its Spanish, with who checked it. Only rows with `checked_by` filled in show to the public. See "Spanish" below | pages directly (with `?lang=es`) | within about 10 min |
| `spanish_glossary.csv` | Fixed Spanish terms DeepL must use: NWS alert names, the status words, names kept in English | `scripts/translate_spanish.py` (DeepL drafts) | next DeepL run |
| `rain_frequency.csv` | Rain depths (in) for the 1-, 2- and 5-year storms at each rain gauge and duration (15 min – 48 hr), from NOAA Atlas 14, with the level they set (1 Heavy · 2 Very heavy · 3 Severe) and 10/25/100-year values for reference | data job (creek status layer, staff preview) | next data run |
| `creek_facts.csv` | Each creek's cities and communities, where it drains, and a short description, for the fact sheets | fact sheets only | next fact-sheet rebuild |
| `gauge_facts.csv` | Each creek gauge's record, reporting pattern, history and known issues, for the fact sheets | fact sheets only | next fact-sheet rebuild |
| `rising_fast_results.csv` | Rising-fast results per gauge, written by `scripts/evaluate_rising_fast.py` (don't edit by hand) | fact sheets only | when the evaluation is rerun |
| `onerain_dashboard_thresholds.csv` | OneRain's own thresholds on each sensor (creek height and rain), read from saved OneRain pages (reference; FEWS doesn't use them), with a NOAA Atlas 14 or USGS-record comparison | fact sheets only | when OneRain settings change |
| `onerain_alarm_rules.csv` | OneRain's alarm rules (what sends a text alert, and whether each rule is on), read from OneRain's admin rule list (reference; the 2026 Update sends no texts) | fact sheets only | when OneRain's rules change |
| `city_feeds.csv` | Cities' own posts about flooded or closed streets: one row per source. `url` is an RSS/Atom feed (San Bruno's CivicPlus News Flash and Alert Center) or, for a city with no feed, its emergency page with "AS OF <date> AT <time> – <title>" alerts (South San Francisco), or the SMC Alert Sheet's CSV (city `SMC Alert`; see `SMC_ALERT_SETUP.md`; a row starting with `#` is switched off); `creeks` and `side` place the posts; `lat` (the city's latitude) picks the tide gauge for a post's cause | data job (`scripts/road_closures.py`) → Storm Tracker, monthly summary | next road-closure run (about 10 min) |
| `impacts.csv` | **What happened on the ground that no feed reports**: damage, flooding, closures, evacuations. One row each: `date` (YYYY-MM-DD), `time` (HH:MM, optional), `place` (a city or community in `places.csv`), `side` (bay or coast), `kind` (flooding, damage, road, evacuation, other), `what` (one or two plain sentences), `source` and `link` (https). Started 2026-11-26 with the Pacifica Pier | data job (monthly summary, every month kept) and `StormTracker.html` directly | next data run; Storm Tracker within about 10 min |
| `places.csv` | Each city and unincorporated community: Bayside or Coastside, its supervisorial district (both, for a city split between two), its AB 825 city seat (North, Central, South, Coastal; blank for unincorporated; kept for later, not shown yet) | data job (`scripts/monthly_summary.py`) → `MonthlySummary.html` | next data run |
| `creek_places.csv` | The communities each creek's flood levels and status are for (downstream of the gauge), separated by `;` | data job (monthly summary) | next data run |
| `monthly/YYYY-MM.md` | **The words at the top of each month's summary**, written by staff (plain text; `#` and `##` headings, `-` lists, `**bold**`). The facts under them build themselves. | `MonthlySummary.html` directly | within about 1 min |
| `factsheets/` | **One fact sheet per creek, generated** from the tables above by `scripts/build_creek_factsheets.py` (the **Rebuild creek fact sheets** Action reruns it whenever a table changes). Don't edit these pages; edit the tables. | — | automatic |
| `proposed/` | Drafts for the creek status layer: 10 more creeks and their gauges. See `proposed/README.md` | **not read** | — |

Where each number came from, and who has signed off, is in **[THRESHOLDS_BASIS.md](THRESHOLDS_BASIS.md)**.
The "rapidly rising" rule and each gauge's setting are explained in **[RISING_FAST_BASIS.md](RISING_FAST_BASIS.md)**.

## Editing

1. In GitHub, open the file and click the pencil (edit), or download it, edit it in Excel and upload it back to this
   folder with "Add files via upload". If you use Excel, save as **CSV UTF-8 (Comma delimited)**.
2. Don't rename or reorder the columns, and don't change the `key`, `creek` or `gauge` codes in the first columns
   (pages look rows up by them). Add rows freely in `thresholds.csv`.
3. Fill in `checked_by` and `checked_on` (e.g. `SS`, `2026-10-14`) when you check a row. The pages ignore these
   columns; they are your sign-off record.
4. Commit. Check the result on the pages after the times above.

In `display_text.csv`, write plain text. It is always shown as text (HTML tags show up literally). `{station}`
and `{mhhw}` in `mhhw_definition_home` are filled in automatically. Links (`url_...`) must start with `https://`.

## If something is wrong in a file

Nothing goes blank:

- **creeks.csv, creek_gauges.csv, thresholds.csv, tide_stations.csv (data job):** the job keeps using the last
  good settings, keeps publishing creek readings, and the run shows as **failed** in the repo's **Actions** tab with
  the file, row and problem ("thresholds.csv row 5: level must be 1-4 and value a positive number"). GitHub can
  email about failed runs (it goes to whoever last edited the workflow's schedule, per their notification settings).
- **settings.csv, tide_stations.csv, display_text.csv (pages):** a bad value keeps its built-in value. The home
  page's System status card shows a **Settings files** line listing the problem, and the kiosk's bottom bar shows
  "⚠ Settings file problem".

The built-in values are in `lookups.js` (top of the repo). They are only a fallback; the CSV files are what to edit.

## Columns

**creeks.csv** — `creek` code (used in links, e.g. `Creeks.html#belmont`) · `order` on the creek buttons ·
`name` · `short_name` (buttons) · `tide_station` (NOAA number, must be in `tide_stations.csv`) · `rain_windows_min`
(rain totals shown, in minutes, separated by spaces: `15 30 60 180 1440`) · `running_rain_gauge` /
`running_rain_min` / `running_rain_label` (optional running-total graph; its line is that gauge's rain trigger for
the same minutes) · `intro` (sentence under the creek name) · `note` (what the level colors mean) · `preview_only`
(`yes` = staff preview only: the creek appears only on pages opened with `?preview=1`, never on the public pages;
`tide_station` may be blank for these).

**creek_gauges.csv** — `creek` · `gauge` code (used in `thresholds.csv`; don't change it once data exists) ·
`type` (`stage` or `rain`) · `label` (short name on the pages) · `site_name` (stage: full OneRain site name) ·
`where` (rain: e.g. "upper watershed") · `onerain_number` · `site_id`, `site`, `device_id`, `device` (from the
sensor's OneRain page address: Sites › site › sensor) · `reports` (stage: `on change` if OneRain only stores a
reading when the level changes, `interval` if on a schedule; sets how long a silence means "offline") · `tidal`
(stage: `yes` if the level rises and falls with the tide; such gauges count as "rapidly rising" only after rain) ·
`rise_ft` (stage: how much the level must rise in an hour to count as "rapidly rising" at this gauge, in ft from
0.05 to 10; `off` = not used here; blank = `RISE_FT` in settings.csv; basis in `RISING_FAST_BASIS.md`) ·
`note` (shown with the gauge's thresholds) · `role` (optional; rain: blank or `primary` = shown on the pages,
`supporting` = a hillside gauge that only counts toward the creek's rain level in the creek status layer; OneRain
`onerain_number` can be letters and digits, e.g. `PUL`) · `source` (blank/`onerain`, or `usgs` for a USGS stream
gauge: then fill `usgs_site` with the USGS number and leave the OneRain columns blank; its gage height is read from USGS).

**thresholds.csv** — `creek` · `gauge` · `gauge_name` (for people; not used) · `type` (`stage` or `rain`) ·
`minutes` (rain only) · `level` (1 Flood Monitoring, 2 Flood Watch, 3 Flood Warning, 4 above Flood Warning; sets
the color) · `name` (shown; blank = the standard name for the level) · `value` (ft for stage, in for rain) ·
`tide_at_least_navd88` (rain + tide triggers: tide at the creek's station at or above this, ft NAVD88) · `source`
· `notes` (shown with the threshold) · `public_note` (optional, stage levels: what happens on the ground at
this level, e.g. Atherton's road spill. Its line is always drawn on the creek graph, and when the creek reaches a
level 4 with a public note, the cards give the note as the reason instead of "at its Flood Warning level").

**runup_beaches.csv** — `id` · `name` · `lat`, `lon` (the beach; the job looks for the NWS forecast grid cell with waves just offshore) · `slope` (foreshore slope, rise over run, e.g. 0.05 = 1 in 20; placeholders until surveyed) · `wave_factor` (1 = fully exposed; below 1 for a beach sheltered by a point or breakwater, set by checking against photos) · `flag_ft_navd88` (optional: a height that matters, such as the back of the beach, a path or a parking lot, ft NAVD88; the staff table marks days that reach it) · `flag_what` (what that height is) · `basis` (keep the word PLACEHOLDER until the slope is surveyed; the staff view says so) · `checked_by` · `checked_on`. Staff only; nothing public uses it.

**tide_stations.csv** — `station` (NOAA number) · `name` · `mhhw_navd88_ft` (the "average high tide" line on every
tide graph and the threshold for "above MHHW") · `mllw_to_navd88_ft` (add to a MLLW height to get NAVD88; used to
show OneRain's Redwood City tide in NAVD88 on the sensor map) · `used_for` · `source`.

**settings.csv** — `key` · `value` · `unit` · `used_on` · `what_it_does`. Each value has an allowed range (in
`lookups.js`); a value outside it is ignored and reported.

**tide_tracker_levels.csv** — extra levels the staff tide tracker (TideTracker.html) counts days and hours at, besides
MHHW and NOAA's derived minor flooding level, which come from NOAA's datums: `station` (NOAA id) · `key` (`oneyear`,
`flood`, or any short name) · `level_ft` (ft NAVD88) · `label` · `source`. Changes show within the hour.

**extreme_tides.csv** (optional) — staff values for the tide tracker's return periods, used instead of the 2016 study's
levels the data job reads from BCDC: `station` (NOAA id) · `return_years` (1, 2, 5, 10, 25, 50, 100, 500) · `level_ft` (ft NAVD88) ·
`source`.

**display_text.csv** — `key` · `text` · `shown_on` · `notes`.

**rain_frequency.csv** — `onerain_number` (rain gauge) · `gauge` (its code in `creek_gauges.csv`, if it's already live) ·
`site_name` · `minutes` (duration) · `ari_years` (the storm: 1-, 2-, 5-, 10-, 25-, 100-year) · `aep_pct` (chance in any year)
· `level` (1 Heavy, 2 Very heavy, 3 Severe; blank = reference only; **edit this column to change the cutoffs**) · `name` ·
`value_in` · `lat` / `lon` (where NOAA's estimate is for) · `source` · `notes`. Regenerate the depths with the
**Atlas 14 pull** workflow (`scripts/fetch_atlas14.py`) rather than editing them by hand.

## Spanish (staff, 2026-12-09)

The public pages (home, Creeks, Tides, Map and the gauge pages) can show in Spanish. The same pages, not a copy:
with Spanish on, any English phrase that has a reviewed row in `spanish.csv` shows its Spanish instead. Anything
without a reviewed row stays in English, so a missing line never breaks a page. Dates and times switch to Spanish
formatting on their own. Text that comes from outside FEWS as it is (the wording inside NWS alerts, city and Caltrans
posts) stays in English.

**Seeing it.** Add `?lang=es` to a page address (`?lang=en` goes back; the browser remembers the choice). Add
`&draft=1` to also see the unreviewed DeepL drafts (reviewers; it stays on for that browser tab). The **Español**
button in the header shows for everyone only once `SPANISH_PUBLIC` in `settings.csv` is 1.

**The columns of `spanish.csv`.**
- `english`: the phrase as the page shows it. `{n}` stands for any number or time ("{n} min ago" covers "12 min ago"),
  `{time}` and `{date}` for a time or date, `{name}` for a place or creek name, and the `{...}` blanks from
  `display_text.csv` keep their names. Don't edit this column: a changed English phrase is a new row.
- `spanish`: the Spanish, with the same `{...}` blanks, in any order Spanish needs ("hace {n} min").
- `priority`: 1 = status words, what to do, warnings, 911 (review first); 2 = shown often; 3 = the rest.
- `where`: which page (and part of it) shows it; `note`: the `display_text.csv` key, an example, or a **`check:`**
  line when the DeepL draft didn't use a glossary term or lost a blank.
- `checked_by`, `checked_on`: **fill these in when the Spanish is right.** Only then does the row show to the public.
- `last_seen`: the last time a page was seen showing the phrase. A row not seen for months can be deleted.

**Adding and translating rows.** Run the **Spanish phrases** Action (Actions tab, "Run workflow"). It opens every
public page in Spanish mode, with the live data and again as a made-up storm, adds every phrase that has no row yet
(and new lines in `display_text.csv`), fills new rows with DeepL drafts if the `DEEPL_API_KEY` repository secret is
set (a DeepL API Free key is enough), and saves the updated `spanish.csv` under the run's **Artifacts**. Rows that
already have Spanish are never changed. Upload it here after the reviewer has been through it, or as it is: drafts
stay hidden from the public until they're checked. Without an API key: `python scripts/translate_spanish.py
lookups/spanish.csv --export to_deepl.txt`, translate that file at deepl.com/translator/files, then `--import` it.

**Editing in Excel.** Save as **CSV UTF-8**, or the accents break.

## Not in these files (still in page code)

- Sentence structure of the computed lines (e.g. "Tides higher than an average high tide: today about 1–3:30 PM"),
  page headings and button names.
- Level colors (yellow / orange / red / purple) — part of the design and the color-blind checks.
- Kiosk display settings (tab rotation, burn-in shift, refresh timing) — top of `ShorelineKiosk.html`.
- King Tide days and the high tide calendar are worked out from NOAA's Redwood City tide table each time (`tide_season.js`); the flood level is `TIDE_RED_FT_RWC` and the King Tide level (the 1-year tide) is `KING_TIDE_FT_RWC` in `settings.csv`.

## Embedding on another website (staff, 2026-11-11; updated 2026-11-12)

Any public page can sit in an iframe on oneshoreline.org. Links to other websites open as the whole page, not inside
the FEWS box. A slim line at the top of each page in the box has an "Open full size" link that opens the same page on
its own (the GitHub address) in a new tab (2026-11-24; not on `?embed=1` widgets, and only on pages that load lookups.js). There are two ways to size the box:

**Window (recommended):** the box is about one screen tall and FEWS scrolls inside it, so the menu stays on screen the
same way it does on the site itself (the bottom bar on phones, the tab strip at the top on computers). No script needed:

```html
<iframe src="https://oneshorelinesmc.github.io/oneshorelinefews/index.html"
  title="San Mateo County flood early warning"
  style="display:block; width:100%; max-width:100%; height:85vh; min-height:560px; border:0;"></iframe>
```

`85vh` is 85% of the screen's height; adjust it so the website's own header still shows above the box.

**Fit:** the box grows to the full height of each page, so there is no scrolling inside it, but the menu can't stay on
screen (it sits at the top of the page). Add `?fit=1` to the address and the script below:

```html
<iframe id="fews" src="https://oneshorelinesmc.github.io/oneshorelinefews/index.html?fit=1"
  title="San Mateo County flood early warning"
  style="display:block; width:100%; max-width:100%; height:1400px; border:0;"></iframe>
<script>
  window.addEventListener("message", function (e) {
    if (e.origin !== "https://oneshorelinesmc.github.io") return;
    var h = e.data && e.data.fews_height;
    if (h > 200 && h < 20000) document.getElementById("fews").style.height = h + "px";
  });
</script>
```

Either way, use a width of 100%, never a fixed number of pixels, or it runs off the side on phones.
