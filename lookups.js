/* FEWS shared lookups: reads the staff-maintained files in lookups/ for every page.
 *
 *   lookups/settings.csv       numbers the pages use (rapidly-rising rule, offline timing, NOAA forecast rules, ...)
 *   lookups/tide_stations.csv  NOAA tide stations and their MHHW (ft NAVD88)
 *   lookups/display_text.csv   wording shown on the pages (disclaimer, SMC Alert note, status words, contact info, ...)
 *
 * Creeks, gauges and thresholds (lookups/creeks.csv, creek_gauges.csv, thresholds.csv) reach the pages through the
 * data job's creeks.json instead.
 *
 * Load this file just before a page's own script. It works right away with the built-in values below (the
 * fallback if a file can't be read), then reads the CSV files and calls each page's LOOKUPS.onChange handler.
 * A value that is missing or doesn't make sense keeps its built-in value and is listed in LOOKUPS.problems.
 * Everything from the files is shown as plain text (never as HTML), and links must be https:// addresses.
 */
(function () {
  "use strict";
  var BASE = "lookups/";
  var RELOAD_MIN = 30;   // pick up edits without restarting the kiosk

  // Built-in values: used only until (or if) the CSV files can't be read. Edit the CSV files, not these.
  // [value, smallest allowed, largest allowed]
  var SETTINGS = {
    RISE_FT: [0.5, 0.05, 10], RISE_MINUTES: [60, 5, 720], RISE_FRESH_MIN: [90, 5, 720],
    RISE_REF_LATE_MIN: [15, 0, 240], RISE_CONFIRM_MIN: [20, 0, 120], RISE_CONFIRM_FRACTION: [0.5, 0, 1], RISE_HOLD_MIN: [30, 0, 240],
    RISE_TIDAL_RAIN_IN: [0.10, 0, 5], RISE_TIDAL_RAIN_HOURS: [3, 0.25, 48], RISE_ETA_HOURS: [3, 0.25, 48],
    GAUGE_QUIET_HOURS: [13, 0.5, 168], STAGE_SILENT_RAIN_MIN: [90, 15, 720], RAIN_NEAR_IN: [0.05, 0.01, 1], RAIN_NEAR_GAUGES: [2, 1, 10], GAUGE_QUIET_HOURS_INTERVAL: [3, 0.25, 168], CREEK_DATA_LATE_MIN: [30, 5, 1440],
    SITE_QUIET_HOURS: [24, 1, 336], SITE_OLD_READING_HOURS: [3, 0.25, 168], SITE_DATA_LATE_MIN: [45, 5, 1440],
    MODEL_MAX_AGE_HOURS: [12, 1, 72], MODEL_MIN_AHEAD_HOURS: [6, 0, 72],
    OFFSET_RECENT_HIGHS: [4, 1, 14], OFFSET_NOTE_FT: [0.2, 0.01, 5], OFFSET_HIGH_FT: [0.5, 0.01, 10],
    // recent offset after the NOAA projection (tide_offset.json from scripts/tide_offset.py, which uses BAY_OFFSET_DAYS)
    BAY_OFFSET_DAYS: [14, 7, 31], BAY_OFFSET_SHOW: [1, 0, 1], BAY_OFFSET_AT_HIGH_TIDE: [1, 0, 1], BAY_OFFSET_MIN_FT: [0.1, 0, 2], BAY_OFFSET_MAX_AGE_HOURS: [48, 6, 168], BAY_OFFSET_AHEAD_DAYS: [42, 3, 90], TIDE_OUTLOOK_SHOW: [1, 0, 1], ENSO_MIN_ONI: [0.5, 0, 2], TIDE_OUTLOOK_MAX_AGE_DAYS: [21, 7, 60],
    // creek status layer (the data job uses the same ranges, scripts/creek_signals.py)
    RAIN_SEVERE_CONFIRM_GAUGES: [2, 1, 5], RAIN_SILENT_MIN: [60, 15, 720], TREND_WINDOW_MIN: [30, 5, 240], TREND_MAX_WINDOW_MIN: [120, 15, 360], TREND_STEADY_FT_PER_HR: [0.1, 0.01, 2], TIDE_RISING_LOOKAHEAD_HOURS: [3, 0.5, 12], BE_READY_FROM_RAIN: [1, 0, 1],
    // flood reports (scripts/fetch_community_flood_reports.py, CommunityFloodReports.html, SiteMap.html)
   
    TIDE_RED_FT_RWC: [8.5, 6, 15], PROJ_BIAS_CORRECT: [1, 0, 1], PROJ_BIAS_MAX_FT: [0.75, 0, 3], PROJ_BIAS_DAYS: [14, 5, 60], TIDE_NEAR_FT: [0.3, 0, 1], TIDE_LIKELY_MARGIN_FT: [0.6, 0, 3], TIDE_LIKELY_DAYS: [7, 0, 42], TIDE_SCENARIOS_SHOW: [1, 0, 1], WAVES_BIG_FT: [15, 8, 40], WAVES_STALE_HOURS: [12, 2, 72], KING_TIDE_FT_RWC: [8.3, 6, 15], KING_TIDE_FT_MRY: [6.87, 4, 12], TIDE_EXPECTED_HOURS: [48, 6, 72], TIDE_WEATHER_NOTE_FT: [0.25, 0.05, 3],
    MORE_CREEKS_PUBLIC: [1, 0, 1], STATUS_PUBLIC: [1, 0, 1], CREEK_PUBLIC_LEVELS_ONLY: [1, 0, 1], CREEK_PUBLIC_RISING_FAST: [1, 0, 1], STAFF_STATUS_FULL: [0, 0, 1], RAIN_RATING_MAX_MIN: [360, 15, 2880],
    SB_TIDE_W_SF: [0.32, 0, 1], SB_TIDE_W_ALA: [0.36, 0, 1], SB_TIDE_W_RWC: [0.32, 0, 1], TIDE_FLOOD_FT_SB: [8.9, 6, 15], TIDE_MAX_FT_SB: [9.8, 6, 15],
    // NWS rain forecast on creek cards (scripts/nws_forecast.py); the data job uses FORECAST_EVERY_MIN and FORECAST_KEEP_HOURS too
    FORECAST_PUBLIC: [1, 0, 1], FORECAST_SHOW_IN: [0.25, 0, 5], FORECAST_KEEP_HOURS: [12, 1, 48], FORECAST_EVERY_MIN: [60, 15, 360],
    RAIN_NOW_MIN: [60, 15, 180], RAIN_NOW_IN: [0.01, 0.01, 0.5],
    REPORTS_PUBLIC: [0, 0, 1], REPORTS_MAX_AGE_DAYS: [180, 1, 730], REPORTS_MAX_PHOTOS: [40, 0, 200],
    // gauge pages (Gauge.html): storm or normal view
    STORM_MODE: [0, 0, 2], STORM_RAIN_3H_IN: [0.1, 0.01, 2], STORM_RAIN_24H_IN: [0.5, 0.01, 10], STORM_DRY_HOURS: [6, 1, 48],
    // storm tracker (scripts/storm_tracker.py, same ranges): what counts as a storm at a creek
    STORM_MIN_IN: [0.1, 0.01, 2], STORM_WET_IN: [0.01, 0.01, 0.2], STORM_RESPONSE_HOURS: [12, 0, 48],
    // Creeks page Next 3 days box (1 = everyone, 0 = staff view only)
    OUTLOOK_PUBLIC: [0, 0, 1],
    // storm tracker road closures (scripts/road_closures.py reads these; listed here so the pages accept them)
    ROAD_TIDE_FT: [1.0, 0, 5], ROAD_RAIN_IN: [0.25, 0.01, 5], ROAD_RAIN_HOURS: [12, 1, 72],
    // the Español button on the public pages (1 = everyone sees it, 0 = only by link, ?lang=es; see "Spanish" below)
    SPANISH_PUBLIC: [0, 0, 1]
  };
  var TIDES = {
    "9414523": { id: "9414523", name: "Redwood City", mhhw: 7.02 },
    "9414750": { id: "9414750", name: "Alameda", mhhw: 6.37 },
    "9414290": { id: "9414290", name: "San Francisco", mhhw: 5.90 },
    "9413450": { id: "9413450", name: "Monterey", mhhw: 5.48 }   // Coastside Tides
  };
  var TEXT = {
    e911: "In an emergency, call 911.",
    e911_note: "This site shows conditions; no one is watching it to send help.",
    disclaimer: "Data provided for informational purposes only; OneShoreline is not liable for data errors or mis-interpretation of data by users of this site. Thresholds shown are approximate and will be updated as more information about the hydrologic response of the watershed is gleaned from the monitoring data. Actual flood conditions may vary based on channel blockages, sensor errors, or other complications.",
    disclaimer_short: "For informational purposes only; thresholds are approximate.",
    disclaimer_short_map: "For informational purposes only; data are provisional and thresholds are approximate.",
    smc_alert_intro: "Sign up for SMC Alert to get emergency alerts for San Mateo County by text, email or phone.",
    smc_alert_note: "This site does not send alerts. SMC Alert messages are sent by San Mateo County officials and are not set off by the creek, rain or tide readings shown here, so a high reading on this site does not mean an alert has gone out.",
    tide_causes: "Storms, onshore wind, heavy runoff and El Niño conditions can all raise the Bay above the tide table.",
    mhhw_definition_home: "“Average high tide” is Mean Higher High Water (MHHW): the average of each day’s highest tide at the NOAA tide gauge in {station}, {mhhw} ft NAVD88. Tides above it reach farther onto low shorelines, marshes and trails. Based on NOAA tide measurements, the NOAA projection (about 2 days ahead) and the tide table.",
    mhhw_definition: "MHHW (Mean Higher High Water) is the average height of the highest tide each day. Tides above it reach farther up shorelines, marshes and low-lying areas than usual.",
    noaa_forecast_note: "NOAA projection: NOAA\u2019s computer model of San Francisco Bay, about 2 days ahead. It adds storms, wind and ocean conditions to the tide table. Guidance, not an official forecast; follow National Weather Service advisories.",
    predicted_tide_note: "The tide table is the normal tide from the moon and sun, worked out years ahead by NOAA. It doesn't include storm surge, wind or runoff.",
    status_normal: "Normal", status_rain_trigger: "Rain trigger", status_rain_trigger_long: "Flooding likely (rain)",
    status_offline: "Offline", status_offline_long: "Gauge offline", status_delayed: "Data delayed", status_delayed_short: "Delayed",
    contact_org: "OneShoreline", contact_district: "San Mateo County Flood and Sea Level Rise Resiliency District",
    contact_phone: "(650) 844-8310", contact_email: "info@oneshoreline.org", contact_website: "oneshoreline.org",
    contact_address_1: "1700 S. El Camino Real, Suite 502", contact_address_2: "San Mateo, CA 94402",
    url_website: "https://www.oneshoreline.org", url_contact: "https://www.oneshoreline.org/contact-oneshoreline",
    url_smc_alert: "https://www.smcgov.org/dem/smc-alert",
    // Creek status layer (staff preview; THRESHOLDS_BASIS.md §10). {words} are filled in by the pages.
    verdict_likely: "Flooding likely",
    verdict_likely_todo: "Move away from the creek and low areas now. Follow instructions from local officials.",
    verdict_ready: "Be ready",
    verdict_ready_todo: "Stay away from the creek. Be ready to move to higher ground if local officials tell you to.",
    verdict_alert: "Stay alert",
    verdict_alert_todo: "Avoid creek banks, low spots and flooded streets. Check back often.",
    verdict_none: "No alerts",
    verdict_none_todo: "Nothing unusual right now. Conditions can change quickly during storms.",
    card_more: "View creek details",
    card_more_aria: "View details for {creek}",
    summary_normal_line: "Creek levels are normal at OneShoreline’s monitoring locations.",
    summary_normal_other: "Creek levels are normal at OneShoreline’s other monitoring locations.",
    summary_nodata: "No recent readings from {creeks}.",
    summary_out: "Creek gauge out of service: {creeks}.",
    summary_caveat: "Flooding can still happen in places without creek monitoring, including streets and low-lying areas.",
    summary_asof: "Creek readings as of {time}",
    howto_link: "New to this page? Learn how creek alerts work and what to do when levels rise.",
    howto_alerts_h: "Alerts for each creek",
    howto_levels_h: "Creek levels",
    howto_levels: "Each creek has levels set by OneShoreline and is measured at one or more creek monitoring locations. A creek’s details page lists its levels in feet.",
    howto_lv_normal: "Below the creek’s first alert level.",
    lv_monitoring: "Monitoring",
    lv_watch: "Watch",
    lv_warning: "Warning",
    howto_trend_h: "Rising, falling or holding steady",
    howto_trend: "Which way the creek level is moving in its latest readings. Rising fast means it is climbing quickly.",
    howto_rain_h: "Rainfall",
    howto_nws_h: "OneShoreline and the National Weather Service",
    brief_location: "Monitoring location",
    brief_level: "Creek level",
    brief_more_gauges: "+{n} more gauges",
    rain_none_card: "None recorded",
    quiet_title: "Creeks with established flood thresholds",
    quiet_some: "Creeks with no alerts ({n})",
    city_coverage: "Streets and low areas elsewhere in {city} can flood too.",
    city_all: "Show all monitored creeks",
    verdict_nodata_todo: "Check local conditions and official alerts.",
    why_warning: "The creek is at its Flood Warning level.",
    why_watch: "The creek is at its Flood Watch level.",
    why_monitoring: "The creek is higher than usual.",
    why_normal_rain: "The creek is normal now, but {rain} rain could make it rise quickly.",
    why_rising_fast: "The creek is rising fast.",
    why_rain: "{Rain} rain in this creek's area.",
    why_stale: "Our rain gauge for this creek hasn\u2019t reported since {time}.",
    why_sanmateo: "Crystal Springs Reservoir holds back much of this water.",
    tide_rising_line: "Rising tide: water near the Bay drains slowly until about {time}.",
    rain_heavy: "Heavy",
    rain_vheavy: "Very heavy",
    rain_severe: "Intense",
    trend_fast: "Rising fast",
    trend_rising: "Rising",
    trend_steady: "Holding steady",
    trend_falling: "Falling",
    summary_likely: "Flooding likely at {creeks}.",
    summary_ready: "Be ready near {creeks}.",
    summary_alert: "Stay alert near {creeks}.",
    summary_alert_many: "Stay alert near {n} other creeks.",
    summary_none: "No creek flood alerts at monitored locations",
    summary_none_area: "No creek flood alerts at monitored locations near {area}",
    city_title: "Find flood information for your city",
    city_choose: "Choose a city or community",
    city_creeks: "Creeks OneShoreline monitors in or near {city}",
    city_none: "No alerts at OneShoreline’s creek monitoring locations near {city} right now.",
    city_other: "Another place in San Mateo County",
    city_other_note: "OneShoreline doesn’t monitor a creek there yet. Follow National Weather Service alerts and watch for flooding where you are.",
    banner_likely: "Flooding is likely at {creeks}. If you are in danger, call 911.",
    home_reason_warning: "At flood level",
    home_reason_watch: "Close to flood level",
    home_reason_monitoring: "Higher than usual",
    home_reason_and_fast: "and rising fast",
    home_reason_and_rising: "and rising",
    home_reason_rising_fast: "Rising fast",
    home_reason_rising: "Rising",
    home_reason_normal_rain: "Normal for now, but rain could raise it quickly",
    home_reason_trigger: "enough rain to cause flooding",
    home_reason_trigger_tide: "enough rain, with a high tide, to cause flooding",
    home_reason_offline: "creek gauge not working, so this is based on rain",
    home_none: "No alerts at OneShoreline’s creek gauges right now",
    home_none_offline: "{creeks} gauge not reporting",
    home_none_note: "Conditions can change quickly in a storm; watch for National Weather Service alerts and flooding where you are.",
    home_creek_scope: "Creek alerts come from creek gauges and rain: they warn when a creek rises enough to flood downstream. They don’t show high-tide flooding in low-lying areas along tidally connected creeks.",
    home_creek_scope_link: "See Bay tides ›",
    gauge_more_onerain: "OneRain has this gauge’s full record, every raw reading, data downloads and the alarm settings. This page shows the last two days, for decisions during a storm.",
    gauge_more_usgs: "USGS has this gauge’s full record, flow as well as level, and data downloads. This page shows the last two days.",
    tide_day_astro: "Astronomical high tide: the tide table reaches the 1-year tide ({ft})",
    tide_day_astro_short: "Astronomical high tide (the tide table reaches the 1-year tide)",
    tide_upcoming_note: "Based on the tide table plus current conditions: NOAA’s projection for the next 2 days, then how high the {water} has been running. Coastal storms after that aren’t included and can push water higher.",
    home_none_some: "No creek alerts at the {n} creeks with established flood thresholds and a working gauge.",
    home_gauge_part_note: "{creek} ({gauge}): one of its creek gauges is out of service; the other still reports.",
    gloss_mhhw: "Average high tide (MHHW, Mean Higher High Water): the average height of the higher of each day\u2019s two high tides, {mhhw} ft NAVD88 here. A tide above it is higher than usual; it doesn\u2019t necessarily mean flooding.",
    gloss_flood: "Flood level: {red} at Redwood City, OneShoreline\u2019s provisional level for flooding near the Bay shoreline and in low-lying areas along tidally connected creeks.",
    gloss_flood_coast: "Flood level: no coastside flood level has been set yet.",
    gloss_measured: "Measured: what NOAA’s tide gauge has recorded (preliminary data).",
    gloss_table: "Tide table: the normal tide from the moon and sun, worked out years ahead. It doesn’t include storms or ocean conditions.",
    tide_cal_source_short: "Heights at NOAA\u2019s Redwood City tide gauge (9414523), {units}.",
    tide_cal_source_short_coast: "Heights at NOAA\u2019s Monterey tide gauge (9413450), {units}.",
    tide_cal_source_short_ala: "Heights at NOAA\u2019s Alameda tide gauge (9414750), {units}.",
    home_none_count: "No creek alerts at the {n} creeks with established flood thresholds.",
    home_alerts_one: "1 creek with an alert",
    home_alerts_many: "{n} creeks with alerts",
    home_gauge_out_note: "{creek}: creek gauge out of service, so its level isn’t known right now.",
    home_gauge_silent_note: "{creek}: creek gauge not reporting, so its level isn’t known right now.",
    tide_flood_where: "near the Bay shoreline and in low-lying areas along tidally connected creeks",
    tide_flood_where_short: "near the Bay shoreline and tidal creeks",   // kiosk one-line versions
    hero_tide_head: "Flooding likely near the Bay shoreline and in low-lying areas along tidally connected creeks {when}",
    hero_tide_strip: "{when}: flooding likely near the Bay shoreline and tidal creeks",   // kiosk alert strip: one line, time first
    hero_tide_peak: "highest around {time}",
    hero_tide_source: "Based on NOAA’s projection for the Redwood City tide gauge. No National Weather Service coastal flood alert is in effect.",
    hero_none: "No active National Weather Service alerts",
    hero_none_sub: "San Mateo County. No flood-level Bay tides in the next 7 days and no creek alerts.",
    hero_none_checked: "San Mateo County · checked {time}",
    home_row_bay: "Bay tides",
    home_row_coast: "Coast tides",
    home_row_creeks: "Creeks",
    home_row_normal: "Normal",
    home_row_nodata: "No data right now",
    home_row_tide_quiet: "No higher-than-usual tides in the next 7 days",
    home_row_no_flooding: "below the flood level",
    tide_head_below_red_plain: "Below the flood level",
    tide_head_see_nws: "See the National Weather Service alert",
    home_row_see_nws: "see the National Weather Service alert",
    home_row_rain: "Rain forecast",
    home_rain_amount: "{d3} inches over the next 3 days",
    home_rain_peak: "heaviest {start} to {end}, about {inches} inches",
    home_rain_24: "next 24 hours: {d1} inches",
    home_rain_note: "National Weather Service forecast for the creek watersheds",
    home_rain_none: "Little or no rain",
    home_rain_none_det: "Up to {d3} inches over the next 3 days",
    home_rain_stale: "not updated in the last hour",
    home_rain_source: "Source: National Weather Service, issued {time}",
    home_rain_source_atlas: "; storm size from NOAA Atlas 14",
    home_rain_size: "If the forecast holds: about a {size} storm ({aep} chance in any year), {inches} inches in {hours} hours at {gauge}, {creek}. Short bursts can be heavier than the forecast shows",
    home_row_oos_rain: "{creek}: creek gauge out of service, rain alerts still on",
    still_watching: "Its rain gauge at {gauge} is still reporting ({rain} in of rain in the last 24 hours), so its rain alerts still work: {rules}.",
    still_rule: "{label} above {inches} in",
    still_rule_tide: "{label} above {inches} in at a high tide",
    tide_head_surf: "Tides are normal, but the National Weather Service has a {event} {until}. Waves can run far up beaches and over rocks and jetties",
    tide_head_surf_also: "The National Weather Service also has a {event} {until}: waves can run far up beaches",
    tide_word_surf: "High surf",
    tide_word_beach: "Beach hazards",
    creek_card_nws_none: "No NWS flood alerts",
    creek_card_local: "Our creek gauges: {status}",
    tide_bay_sf_note: "San Francisco’s gauge, which agencies and the news often quote, reads about 1 ft lower and peaks about an hour earlier than Redwood City.",
    tide_bay_stretch_note: "Redwood City fits the mid-county shoreline best. From Brisbane to Burlingame, high tides run a little lower and earlier; toward East Palo Alto, a little higher and later.",
    url_prep: "https://www.oneshoreline.org/flood-preparedness",
    prep_button: "Be flood ready",
    prep_alert_line: "How to prepare, and where to get sandbags",
    prep_about: "OneShoreline's flood preparedness page: six steps to take before winter, sandbag sites, flood insurance, and what to do during and after a flood.",
    waves_title: "Waves",
    waves_intro: "The tide heights on this page leave out waves. On the coast, waves can carry water much higher up a beach than the tide alone.",
    waves_buoy_now: "{name}: waves {ft} ft, {s} seconds apart, from the {dir}.",
    waves_buoy_trend: "{ago6} 6 hours earlier, {ago24} 24 hours earlier.",
    waves_fc_head: "National Weather Service marine forecast, waters off San Mateo County",
    waves_fc_big: "Big waves",
    waves_offshore_note: "These are offshore heights. Waves at the beach can be bigger, and sneaker waves can run far up the sand. Never turn your back on the ocean.",
    waves_sum_now: "Waves offshore now: about {ft} ft.",
    waves_sum_fc: "Forecast: up to {ft} ft {when}.",
    waves_unavailable: "Wave readings and the marine forecast are not available right now.",
    waves_card_big: "Big waves forecast offshore: up to {ft} ft {when}",
    home_row_no_alerts: "No alerts",
    home_row_creeks_n: "{n} creeks with established flood thresholds",
    home_row_creeks_others: "{n} other creeks no alerts",
    home_row_out_one: "1 not reporting",
    home_row_out_many: "{n} not reporting",
    smc_alert_button: "Get emergency alerts: SMC Alert",
    smc_alert_short: "This site shows conditions; it doesn’t send alerts.",
    coast_no_level: "No coastside flood level has been set yet.",
    home_quiet: "No alerts",
    home_gauge_down: "creek gauge not working",
    home_map_link: "Not sure which creek is near you? See the map",
    home_updated: "Updated {time}. Creek levels measured by OneShoreline. Also follow the National Weather Service alerts.",
    evac_button: "See if your area has an evacuation order",
    url_evacuation: "https://protect.genasys.com/",
    tide_words: "Tide table and NOAA projection. The tide table is the normal tide from the moon and sun, worked out years ahead. The NOAA projection adds storms, wind, runoff and ocean conditions such as El Niño, from NOAA’s model, about 2 days ahead.",
    lbl_tide_table: "Tide table",
    lbl_expected: "NOAA projection",
    coast_intro: "When the ocean at NOAA’s Monterey tide gauge (the nearest open-coast gauge with live readings) is expected to rise above MHHW in the next 7 days. Waves are not included.",
    ala_intro: "When the Bay at NOAA’s Alameda tide gauge, the gauge FEWS uses for Colma Creek (San Bruno Creek uses a blend of the San Francisco, Alameda and Redwood City gauges), is expected to rise above MHHW in the next 7 days.",
    noaa_forecast_note_coast: "NOAA projection: NOAA\u2019s computer model of the ocean off the coast, about 2 days ahead. It adds storms, wind and ocean conditions to the tide table, but not waves, which can push water much farther up a beach. Guidance, not an official forecast; follow National Weather Service advisories.",
    king_tide_intro_coast: "Here a “King Tide” is a day when the tide table at Monterey reaches the 1-year tide (provisional): a tide so high the ocean reaches it only about once a year on average. These come when the sun and moon line up, mostly in November, December and January. They’re worked out years ahead, so they don’t include storms, waves or ocean conditions. The colors show how high each day’s highest tide reaches at Monterey.",
    king_tide_what_coast: "Around high tide, expect water higher up beaches and around coastal trails, creek mouths and harbors. Waves can reach farther than usual: stay off rocks and jetties and never turn your back on the ocean.",
    tide_cal_source_coast: "Heights at NOAA\u2019s Monterey tide gauge (9413450), {units}: the tide table for each day, and for the next 2 days the NOAA projection, which adds storms and ocean conditions but not waves. Yellow = above the average high tide: higher than usual. No coastside flood level has been set yet. For reference, the 1-year tide here (a tide the ocean reaches about once a year on average) is {king} (provisional).",
    tide_afd_none_coast: "National Weather Service forecasters aren’t mentioning high tides, high surf or coastal flooding.",
    king_tide_intro: "Here a “King Tide” is a day when the tide table reaches the 1-year tide at Redwood City: a tide so high the Bay reaches it only about once a year on average. These come when the sun and moon line up, mostly in November, December and January. They’re worked out years ahead, so they don’t include storms or ocean conditions: a King Tide on a calm day may only wet low paths, while a storm or an El Niño winter can push an ordinary high tide higher. The colors show how high each day’s highest tide reaches at Redwood City.",
    king_tide_what: "Around high tide, expect water on low shoreline paths, marshes and some low roads and parking lots near the Bay. Never drive or walk through floodwater.",
    tide_day_king: "King Tide (1-year tide)",
    tide_day_king_short: "King Tide",
    tide_day_amber: "Higher than an average high tide",
    tide_day_red: "High enough to flood near the Bay shoreline and in low-lying areas along tidally connected creeks (tide table or NOAA projection)",
    tide_day_expected: "Dotted outline: NOAA projection (next 2 days)",
    tide_king_chip: "KING TIDE",
    tide_red_chip: "HIGH WATER",
    tide_level_amber: "higher than an average high tide",
    tide_level_red: "high enough to flood near the Bay shoreline and in low-lying areas along tidally connected creeks",
    tide_red_what: "Stay away from the shoreline, marshes and low roads near the Bay around high tide. Never drive or walk through floodwater.",
    tide_red_home: "That\u2019s high enough to flood near the Bay shoreline and in low-lying areas along tidally connected creeks ({ft} or more at the Redwood City tide gauge).",
    tide_below_red_home: "That\u2019s below the flood level ({ft}, provisional) at the Redwood City tide gauge.",
    tide_head_info: "Higher than usual tide",
    tide_head_red: "High water",
    tide_head_now: "now, until {time}",
    tide_head_below_red: "below the flood level ({ft}; provisional)",
    tide_head_at_red: "at or above the flood level ({ft}; provisional)",
    tide_head_below_red_short: "below the flood level ({ft})",
    tide_head_at_red_short: "at or above the flood level ({ft})",
    mhhw_info: "MHHW (Mean Higher High Water) is the average height of the higher of each day’s two high tides. A tide above MHHW is higher than usual; it doesn’t necessarily mean flooding.",
    tide_red_key: "Flood level: {ft}",
    tide_red_day: "At flood level",
    tide_red_line: "Flood level, {ft} (provisional)",
    tide_red_line_creek: "Bay shoreline overtopping, {ft} (provisional)",
    sb_tide_name: "San Bruno blended",
    sb_tide_note: "Blended tide: no NOAA gauge sits at San Bruno, so this is NOAA\u2019s San Francisco, Alameda and Redwood City gauges weighted by distance, the same way San Bruno\u2019s tide flood threshold was set.",
    sb_tide_threshold: "Flood-risk tide, {ft}",
    tide_king_ref: "King Tide (1-year tide), {ft}",
    tide_expected_ft: "NOAA projects {ft}",
    tide_table_ft: "{ft} in the tide table",
    tide_table_word: "tide table",
    tide_king_line: "King Tide {day}: {ft} around {time}, reaching the 1-year tide",
    tide_next_king: "Next King Tide: {day}, {ft} around {time}",
    tide_weather_higher: "NOAA projects about {diff} ft higher than the tide table",
    lbl_offset: "Tide table + recent offset",
    tide_offset_key: "Tide table + {ft} ft ({water} at high tide, past {days} days)",
    tide_offset_note: "After the NOAA projection ends, the estimate (≈, the gray dotted line) is the tide table plus how much higher the {water} has run at high tide over the past {days} days: {ft} ft on average, easing back toward what is usual for the season over the coming weeks. It isn’t a forecast, and storms can add more.",
    tide_offset_day: "≈ {ft} if the {water} stays high",
    tide_offset_cal: "could reach the flood level: about {ft} if the {water} stays as high as it has been running (an estimate)",
    tide_offset_cal_key: "Dashed orange ring: possible flood level* (only just over it, or more than a week out)",
    tide_maybe_head: "Possible flood-level tides {days} if the {water} stays about {off} ft higher than the tide table, its average at high tide over the past two weeks.",
    tide_proj_adjusted: "Over the past {n} days, NOAA\u2019s projection here ran about {ft} ft {dir} than the gauge measured at high tide, so this page {fix} it by that much.",
    tide_proj_skipped: "Over the past {n} days, NOAA\u2019s projection here ran about {ft} ft {dir} than the gauge measured, more than {max} ft off, so this page leaves it out and uses the tide table plus the recent offset.",
    tide_scen_line: "Flood-level days through {to}: {mid} in the middle path, {low} to {high} across the range (low like {lw}, high like {hw}, when the Bay kept rising all winter). Three plausible paths, not probabilities; this winter is already above anything on record.",
    tide_scen_high_first: "In the high path the first would be {dates}.",
    tide_scen_now_above: "Right now the {water} is running above even the high path ({obs} ft against {high} ft; middle {mid} ft).",
    tide_scen_now_high: "Right now the {water} is running closest to the high path ({obs} ft against {high} ft; middle {mid} ft).",
    tide_scen_now_mid: "Right now the {water} is running closest to the middle path ({obs} ft against {mid} ft).",
    tide_scen_now_low: "Right now the {water} is running closest to the low path ({obs} ft; middle {mid} ft).",
    tide_scen_now_below: "Right now the {water} is running below even the low path ({obs} ft; middle {mid} ft).",
    tide_outlook_plain: "Through {to}, about {n} more days could reach the flood level. An outlook from past winters, not a forecast.",
    tide_outlook_plain_range: "Through {to}, about {n} more days could reach the flood level, and up to {high} if the {water} keeps rising as it has. An outlook from past winters, not a forecast.",
    tide_near_key: "Solid orange ring: close to the flood level (within {ft} ft); not a flooding call",
    tide_near_line: "Close to the flood level (within {ft} ft):",
    tide_near_day: "Close to the flood level: about {ft}",
    tide_steady_start: "If the {water} stays as high as it is now (about {off} ft above the tide table at high tide, not easing), flood-level tides could start {date}{n}.",
    tide_maybe_day: "Possible flood level*",
    tide_likely_day: "Flood level*",
    tide_likely_cal_key: "Orange fill, dashed edge: flood level* (the estimate is {margin} ft or more above it, next {days} days)",
    tide_offset_later: "If the {water} stays {off} ft higher than the tide table (its average at high tide over the past two weeks): {list}",
    tide_offset_assume: "It assumes the {water} stays that high. It isn’t a forecast, and storms can add more.",
    shore_intro: "Low spots along San Mateo County’s Bay shoreline where very high tides can come over the edge, and whether the tides in the coming days and weeks are high enough to reach them.",
    shore_no_list: "The list of low spots isn’t ready yet.",
    shore_no_map: "The map of low spots will appear here once the list is built.",
    shore_head_ok: "Next 2 days: the Bay isn’t expected to reach these low spots",
    shore_head_reach: "Next 2 days: the Bay may reach {n} low spot{s} on this map",
    shore_head_top: "Highest tide: {day}, {ft} at Redwood City ({src}). The lowest spots on this map start at {low}.",
    shore_src_projected: "NOAA projection",
    shore_src_table: "tide table",
    shore_head_later_table: "Next time the tide table reaches any of them: {day} ({n} spot{s}).",
    shore_head_later_ifhigh: "If the Bay stays {off} ft higher than the tide table at high tide, as it has over the past two weeks: {day} could reach {n} spot{s}.",
    shore_head_none_month: "None of these spots is in reach in the next month, even if the Bay stays as high as it has been.",
    shore_head_none_more: "No other spots on this map are in reach in the next month, even if the Bay stays as high as it has been.",
    shore_list_title: "Low spots, lowest first",
    shore_group: "Reached when the tide at Redwood City is {ft}",
    shore_spot_level: "Water can come over the shoreline here when the tide at Redwood City is {ft}.",
    shore_when_projected: "Next 2 days: {day}, NOAA projects {ft}",
    shore_when_table: "Next: {day}, tide table {ft}",
    shore_when_ifhigh: "If the Bay stays {off} ft higher than the tide table: {day}, {ft}",
    shore_not_month: "Not in the next month",
    shore_key_soon: "May be reached in the next 2 days",
    shore_key_later: "Reached later this month (tide table)",
    shore_key_high: "Only if the Bay stays as high as over the past two weeks",
    shore_key_none: "Low spot, not in reach this month",
    shore_about_what: "These are places where the San Francisco Bay Conservation and Development Commission (BCDC) mapped water coming over the shoreline when the Bay is 1, 2 or 3 feet above an average high tide (MHHW). They are the low parts of the shoreline, not a list of every place that can flood.",
    shore_about_levels: "Each spot’s level is turned into a tide height at NOAA’s Redwood City gauge: the average high tide there plus 1, 2 or 3 feet. The page compares that with the tide table, NOAA’s projection for the next 2 days, and after that the tide table plus how much higher than the tide table the Bay has been running.",
    shore_about_limits: "The maps show still water: waves, wind and rain runoff can add more. They use ground heights from 2010–11, so newer levees or fill may not show. The average high tide differs a little around the Bay, so heights are approximate, mostly on the northern shoreline. Nothing here says a particular home or street will flood.",
    shore_about_offset: "Over the past two weeks the Bay has run about {off} ft higher than the tide table at high tide, on average (over {days} days, at Redwood City). Spots marked “only if the Bay stays high” assume it keeps doing that; it isn’t a forecast.",
    shore_about_draft: "Draft: OneShoreline staff are still checking this list of spots and their names.",
    shore_head_open: "Next 2 days: the Bay may reach open land at {n} low spot{s}, but no buildings or streets",
    shore_exp_buildings: "{n} building{s}",
    shore_exp_streets: "{mi} mi of streets",
    shore_exp_street_short: "a short stretch of street",
    shore_exp_open: "Open land: no buildings or streets",
    shore_key_open: "Open land (no buildings or streets)",
    shore_key_wet: "Marsh, mudflats and ponds (normally wet)",
    shore_key_bld: "Buildings and streets in a low spot (zoom in)",
    shore_key_critical: "Critical facility (BCDC RSAP)",
    shore_key_transport: "Highway, rail or transit (BCDC RSAP)",
    shore_fema_100: "FEMA 100-year flood zone",
    shore_fema_500: "FEMA 500-year flood zone",
    shore_about_exposure: "Marsh, mudflats, ponds and open water are left out of the low spots: they are normally wet at high tide (SFEI Baylands Habitat Map 2020). Each spot lists the buildings and streets in it (San Mateo County GIS) and any critical facilities, highways, rail or transit in it (BCDC’s Regional Shoreline Adaptation Plan data). A spot with none of these is shown faintly as open land, such as a park or field.",
    tide_weather_lower: "NOAA projects about {diff} ft lower than the tide table",
    tide_cal_title: "Coming high tides",
    tide_stats_title: "This season at {gauge}",
    tide_stats_fold: "Highest so far {ft} \u00b7 {n} days {level}",
    tide_stats_fold_flood: "at the flood level",
    tide_stats_fold_oneyear: "at the 1-year tide",
    tide_stats_since: "Since {from}, the start of the water year, from NOAA’s measured water level.",
    tide_stats_max: "Highest water so far",
    tide_stats_mhhw: "Days at or above an average high tide ({ft})",
    tide_stats_flood: "Days at or above the flood level ({ft})",
    tide_stats_oneyear: "Days at or above the 1-year tide ({ft})",
    tide_stats_typical: "typical by this date: {v}",
    tide_stats_running_above: "This past week the {water} ran about {ft} ft above the tide table, from wind, storms and ocean conditions. The calendar’s coming days allow for some of this.",
    tide_stats_running_below: "This past week the {water} ran about {ft} ft below the tide table.",
    tide_stats_running_near: "This past week the {water} ran close to the tide table.",
    tide_stats_when: "The year’s highest tides usually come in December and January (winter King Tides, often with storms), and again in June and July (summer King Tides).",
    tide_stats_nino: "El Niño conditions this year. In past El Niño winters the {water} has tended to run higher than usual.",
    tide_cal_tap: "Tap any day to see its highest tide and time.",
    tide_cal_day: "highest tide {ft} at {time} (tide table)",
    tide_cal_source: "Heights at NOAA\u2019s Redwood City tide gauge (9414523), {units}: the tide table for each day, and for the next 2 days the NOAA projection, which adds storms and ocean conditions. Yellow = above the average high tide: higher than usual, not flooding. Orange with \u201c!\u201d = {red} or more, OneShoreline\u2019s provisional level for flooding near the Bay shoreline and in low-lying areas along tidally connected creeks. For reference, the 1-year tide here (a tide the Bay reaches about once a year on average; SF Bay Tidal Datums and Extreme Tides Study, 2016) is {king}.",
    more_creeks_title: "Creeks with raw data only",
    more_creeks_intro: "Gauge readings from other San Mateo County creeks. These creeks don’t have established flood thresholds, so they have no flood status here: a higher or rising level doesn’t by itself mean flooding. Tap a creek for its graphs.",
    more_creeks_badge: "Raw data only",
    finder_readings_tag: "readings only",
    more_creeks_note: "This creek doesn’t have established flood thresholds, so this is raw data only, with no flood status. A higher or rising level doesn’t by itself mean flooding. In an emergency, call 911.",
    no_flood_level_title: "Flood levels not set yet",
    method_review: "Methodology under review",
    method_review_short: "Under review",
    no_flood_level_many: "OneShoreline is still setting flood levels for these creeks. Until then, their status is based on rain in the hills above and how fast the creek is rising.",
    no_flood_level: "OneShoreline is still setting flood levels for this creek. Until then, its status is based on rain in the hills above and how fast the creek is rising, shown below.",
    limited_rain: "Rain gauges may miss storms here",
    nws_separate: "This page shows creek conditions measured by OneShoreline. It is separate from National Weather Service alerts; follow whichever is more serious.",
    why_trigger: "Rain has reached this creek's flooding trigger.",
    why_trigger_tide: "Rain and a high tide have reached this creek’s flooding trigger: {inches} in of rain in the last {window} while the Bay tide is high.",
    why_trigger_tide_level: "The creek gauge can read below Flood Warning while this trigger is met: the trigger warns of flooding downstream, where the high Bay tide backs up the water (for Belmont, near Industrial Road and Shoreway), which the gauge doesn’t measure. It ends when the tide drops or the rain over the window falls below the trigger.",
    why_gauge_offline: "The creek gauge isn't reporting, so this status comes from the rain.",
    rain_none: "No rain",
    rain_now: "Raining",
    fc_row: "Rain expected",
    fc_value: "Next 24 hr: {d1} · next 3 days: {d3}",
    fc_peak: "Heaviest: {inches} in, {start} to {end}",
    fc_note: "National Weather Service forecast, issued {time}. A forecast, not a measurement; it doesn’t change the status.",
    fc_stale: "Not updated since {time}.",
    board_col_creek: "Creek",
    board_col_status: "Status",
    board_col_why: "Why",
    board_col_rain: "Rain now",
    board_col_since: "Since",
    verdict_offline: "Not reporting",
    gauge_out: "Out of service",
    verdict_out_of_service: "Gauge out of service",
    why_out_of_service: "The creek gauge at {gauge} is out of service.",
    verdict_delayed: "Not updated since {time}",
    since_line: "Since {time}",
    was_line: "before that: {status}",
    numbers_title: "See the numbers",
    howto_title: "What the alerts and creek levels mean",
    howto_likely: "Flooding likely: move away from the creek and low areas now.",
    howto_ready: "Be ready: the creek could flood. Be ready to move to higher ground.",
    howto_alert: "Stay alert: conditions are getting worse. Avoid creek banks and check back often.",
    howto_none: "No alerts: nothing unusual right now. Conditions can change quickly in a storm.",
    howto_band: "On a creek with an alert, the bar shows where the creek is between its normal level and its flood level, measured at a creek monitoring location. The marker is the latest reading.",
    why_warning_plain: "The creek is at flood level.",
    why_watch_plain: "The creek is close to flooding.",
    lv_below_next: "{ft} ft below the next flood level",
    lv_above_top: "above its highest flood level",
    trig_span: "{trigger} met since {time}: Flooding likely",
    key_flood_levels: "Dashed lines: flood levels",
    key_flood_level_one: "Flood level",
    howto_rain: "Rain is compared with how often that much rain falls at the same gauge: Heavy (about once a year), Very heavy (about once every two years), Intense (about once every five years).",
    eoc_action_likely: "",
    eoc_action_ready: "",
    eoc_action_alert: "",
    changed_title: "Changed in the last hour",
    staff_legend: "Rain levels: Heavy = at least a 1-year storm for some duration at that gauge, Very heavy = 2-year, Intense = 5-year (NOAA Atlas 14). Storm size and chance in any year are for the heaviest window. Supporting = a hillside gauge that counts toward the creek's rain level but isn't in its rain tables. Trigger = a rain (and tide) rule in thresholds.csv.",
    creek_level_at: "Creek level at {place}",
    creek_level_word: "Creek level",
    rain_row: "Rainfall",
    // Flood reports (CommunityFloodReports.html, SiteMap.html). url_report_form blank = reporting not open yet.
    report_title: "Report flooding",
    report_911: "If anyone is in danger, or water is coming into a home, call 911. This form doesn't send help.",
    report_intro: "Tell OneShoreline where you see flooding: water over a street or path, a creek or the Bay over its banks, or a road closed by water. Staff use reports to learn where and when flooding happens.",
    report_what_happens: "OneShoreline staff read every report. They may add it to the flood reports map with a short description and an approximate location (about a block). Your name, contact details and your own words are never shown on the map. A photo is shown only if staff choose to.",
    report_timing: "Staff review reports during working hours, so a report may take a day or more to appear on the map.",
    report_records: "Reports, including photos, are kept by OneShoreline and may be public records under the California Public Records Act. Leave out anything you don't want shared, such as faces, license plates or house numbers.",
    report_safety: "Don't walk or drive into floodwater to report it or take a photo.",
    report_not_open: "Flood reporting isn't open yet. In an emergency, call 911.",
    report_open_tab: "Open the form in a new tab",
    url_report_form: "",
    report_map_note: "Reports from the public, reviewed by OneShoreline staff. Locations are approximate (about a block). Reports aren't monitored; in an emergency, call 911.",
    report_none: "No reviewed flood reports in the past {days} days.",
    report_seen: "Seen {time}",
    report_type_street: "Water on a street or path",
    report_type_building: "Water in or against a building",
    report_type_road_closed: "Road closed by water",
    report_type_creek: "Creek over its banks",
    report_type_shoreline: "Bay or ocean over the shoreline",
    report_type_other: "Other flooding",
    report_depth_shallow: "Less than ankle-deep",
    report_depth_ankle_knee: "Ankle- to knee-deep",
    report_depth_above_knee: "Above the knee",
    report_depth_unknown: "Depth not given"
  };

  var cur = { settings: {}, tides: {}, text: {} }, handlers = [], L;
  function reset() {
    cur.settings = {}; Object.keys(SETTINGS).forEach(function (k) { cur.settings[k] = SETTINGS[k][0]; });
    cur.tides = {}; Object.keys(TIDES).forEach(function (k) { cur.tides[k] = { id: k, name: TIDES[k].name, mhhw: TIDES[k].mhhw }; });
    cur.text = {}; Object.keys(TEXT).forEach(function (k) { cur.text[k] = TEXT[k]; });
  }

  // CSV with quoted fields (as Excel and Google Sheets save it) -> array of objects keyed by lower-case header
  function parseCSV(s) {
    s = String(s).replace(/^﻿/, "");
    var rows = [], row = [], f = "", q = false;
    for (var i = 0; i < s.length; i++) {
      var ch = s[i];
      if (q) { if (ch === '"') { if (s[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += ch; }
      else if (ch === '"') q = true;
      else if (ch === ",") { row.push(f); f = ""; }
      else if (ch === "\n" || ch === "\r") { if (ch === "\r" && s[i + 1] === "\n") i++; row.push(f); rows.push(row); row = []; f = ""; }
      else f += ch;
    }
    if (f !== "" || row.length) { row.push(f); rows.push(row); }
    var head = (rows.shift() || []).map(function (h) { return h.trim().toLowerCase(); }), out = [];
    rows.forEach(function (r, n) {
      if (!r.some(function (x) { return x.trim() !== ""; })) return;
      var o = { _row: n + 2 }; head.forEach(function (h, j) { o[h] = (r[j] || "").trim(); }); out.push(o);
    });
    return out;
  }
  function safeURL(u) { return /^https:\/\/[^\s"'<>]+$/i.test(u) ? u : null; }

  function apply(files) {
    var problems = [];
    reset();
    if (files.settings) files.settings.forEach(function (r) {
      var k = r.key, d = SETTINGS[k], v = parseFloat(r.value);
      if (!d) { if (k) problems.push("settings.csv row " + r._row + ": unknown key " + k); return; }
      if (!/^-?\d+(\.\d+)?$/.test(r.value) || v < d[1] || v > d[2]) { problems.push("settings.csv row " + r._row + ": " + k + " must be a number from " + d[1] + " to " + d[2]); return; }
      cur.settings[k] = v;
    });
    if (files.tides) files.tides.forEach(function (r) {
      var v = parseFloat(r.mhhw_navd88_ft);
      if (!/^\d{7}$/.test(r.station) || !/^-?\d+(\.\d+)?$/.test(r.mhhw_navd88_ft) || v < -5 || v > 20) { problems.push("tide_stations.csv row " + r._row + ": station or mhhw_navd88_ft not valid"); return; }
      cur.tides[r.station] = { id: r.station, name: r.name || r.station, mhhw: v };
    });
    if (files.text) files.text.forEach(function (r) {
      var k = r.key;
      if (!(k in TEXT)) { if (k) problems.push("display_text.csv row " + r._row + ": unknown key " + k); return; }
      if (!r.text && !/^eoc_action_|^url_report_form$/.test(k)) { problems.push("display_text.csv row " + r._row + ": " + k + " is empty"); return; }   // EOC steps and the report form link may be blank
      if (/^url_/.test(k) && r.text && !safeURL(r.text)) { problems.push("display_text.csv row " + r._row + ": " + k + " must start with https://"); return; }
      cur.text[k] = r.text;
    });
    L.problems = problems;
    if (problems.length && window.console) console.warn("FEWS lookups: " + problems.join("; "));
  }

  function fill(root) {   // elements marked in the page's HTML
    root = root || document;
    Array.prototype.forEach.call(root.querySelectorAll("[data-text]"), function (el) {
      var s = L.text(el.getAttribute("data-text")), m = el.hasAttribute("data-lead") && /^(.+?[.!?])(\s+[\s\S]*)$/.exec(s);
      if (!m) { el.textContent = s; return; }
      var b = document.createElement("b"); b.textContent = m[1];   // first sentence in bold
      el.textContent = ""; el.appendChild(b); el.appendChild(document.createTextNode(m[2]));
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-href]"), function (el) {
      var u = safeURL(L.text(el.getAttribute("data-href"))); if (u) el.setAttribute("href", u);
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-tel]"), function (el) { el.setAttribute("href", L.tel()); });
    Array.prototype.forEach.call(root.querySelectorAll("[data-mailto]"), function (el) {
      var e = L.text("contact_email"); if (/^[^\s@"'<>]+@[^\s@"'<>]+$/.test(e)) el.setAttribute("href", "mailto:" + e);
    });
  }

  function get(name) {
    var v = Math.floor(Date.now() / 600000);   // GitHub Pages caches for 10 minutes; so do we
    return fetch(BASE + name + "?v=" + v, { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error(name + " " + r.status); return r.text(); })
      .then(parseCSV);
  }
  function load() {
    var files = {}, failed = [];
    function one(key, name) { return get(name).then(function (rows) { files[key] = rows; }, function () { failed.push(name); }); }
    var all = [one("settings", "settings.csv"), one("tides", "tide_stations.csv"), one("text", "display_text.csv")];
    if (LANG === "es") all.push(get("spanish.csv").then(function (rows) { files.es = rows; }, function () { files.es = null; }));
    return Promise.all(all).then(function () {
      apply(files);
      if (failed.length) L.problems.unshift("couldn't read " + failed.join(", ") + " (using built-in values)");
      L.loaded = !failed.length;
      if (files.es) setSpanish(files.es);
      fill();
      handlers.forEach(function (fn) { try { fn(); } catch (e) { if (window.console) console.error(e); } });
      langSwitch();
      startSpanish();
    });
  }

  /* Spanish (staff, 2026-12-09). The public pages (PUBLIC_PAGES) can show in Spanish: ?lang=es (remembered on this
     browser; ?lang=en goes back), or the Español button in the header once SPANISH_PUBLIC is 1 in settings.csv.
     The wording comes from lookups/spanish.csv, one English phrase per row with its Spanish: whenever the page shows
     text that matches a row, it shows the Spanish instead. A row whose English has {n} (a number or time) or another
     {name} matches any value there, e.g. "{creek} is rising fast" (the value itself is translated too if it has a row).
     Only rows with checked_by filled in (reviewed) are used; ?draft=1 shows the unreviewed DeepL drafts too, for the
     reviewer. Anything without a row stays in English, so a missing or unreviewed line never breaks the page. Dates and
     times use Spanish formatting (window.FEWS_LOC, which the pages pass to toLocaleString). Text drawn on graphs goes
     through the same table. ?harvest=1 lists what had no row in window.FEWS_MISSES (scripts/spanish_harvest.js).
     The rows come from scripts/spanish_harvest.js and DeepL drafts from scripts/translate_spanish.py; lookups/README.md
     "Spanish" has the steps. */
  var PUBLIC_PAGES = /^(index\.html|Creeks\.html|Tides\.html|SiteMap\.html|Gauge\.html)?$/;
  var langPage = PUBLIC_PAGES.test(location.pathname.split("/").pop());
  function keep(kind, k, v) { try { window[kind].setItem(k, v); } catch (e) {} }
  function kept(kind, k) { try { return window[kind].getItem(k); } catch (e) { return null; } }
  var qLang = (/[?&]lang=(es|en)\b/.exec(location.search) || [])[1];
  if (qLang && langPage) keep("localStorage", "fews_lang", qLang);
  var LANG = langPage && (qLang || kept("localStorage", "fews_lang")) === "es" ? "es" : "en";
  if (/[?&]draft=1\b/.test(location.search)) keep("sessionStorage", "fews_draft", "1");
  var DRAFT = /[?&]draft=1\b/.test(location.search) || kept("sessionStorage", "fews_draft") === "1";
  var HARVEST = /[?&]harvest=1\b/.test(location.search);
  window.FEWS_LOC = LANG === "es" ? "es-US" : "en-US";
  var ES = { exact: {}, pats: [], outs: {}, ready: false };
  if (LANG === "es") {
    document.documentElement.lang = "es";
    // hide the English for a moment while the Spanish loads (at most 2.5 s)
    document.documentElement.classList.add("fews-es-wait");
    var hideSt = document.createElement("style");
    hideSt.textContent = "html.fews-es-wait body{visibility:hidden}";
    (document.head || document.documentElement).appendChild(hideSt);
    setTimeout(function () { document.documentElement.classList.remove("fews-es-wait"); }, 2500);
  }
  if (HARVEST) { window.FEWS_MISSES = {}; window.FEWS_HITS = {}; }
  function norm(s) { return String(s).replace(/\s+/g, " ").trim(); }
  function setSpanish(rows) {
    var exact = {}, pats = [], outs = {};
    rows.forEach(function (r) {
      var en = norm(r.english || ""), es = norm(r.spanish || "");
      if (!en || !es || (!DRAFT && !r.checked_by)) return;
      outs[es] = 1;
      if (!/\{\w+\}/.test(en)) { exact[en] = es; return; }
      // too loose to tell what it matches: under 3 letters of its own ("{n} ft" is fine: only numbers fill it)
      if (en.replace(/\{\w+\}/g, "").replace(/[^A-Za-z]/g, "").length < (/\{(?!n\d*\})\w+\}/.test(en) ? 3 : 1)) return;
      var names = [], rx = "^" + en.split(/(\{\w+\})/).map(function (part) {
        var m = /^\{(\w+)\}$/.exec(part);
        if (!m) return part.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        names.push(m[1]);
        return /^n\d*$/.test(m[1]) ? "(-?\\d[\\d.,:]*)" : "(.+?)";
      }).join("") + "$";
      try { pats.push({ rx: new RegExp(rx), names: names, es: es, en: en, lit: en.replace(/\{\w+\}/g, "").length }); } catch (e) {}
    });
    pats.sort(function (a, b) { return b.lit - a.lit; });   // the most specific pattern first
    ES.exact = exact; ES.pats = pats; ES.outs = outs; ES.ready = true;
  }
  function miss(t, where) {
    if (!HARVEST || !/[A-Za-z]{2}/.test(t)) return;
    var m = window.FEWS_MISSES[t] || (window.FEWS_MISSES[t] = { n: 0, where: where || "" });
    m.n++;
  }
  function tr(s, where) {
    if (LANG !== "es" || s == null) return s;
    var t = norm(s);
    if (!t || !/[A-Za-z]/.test(t) || t in ES.outs) return s;
    var out = null;
    if (t in ES.exact) { out = ES.exact[t]; if (HARVEST) window.FEWS_HITS[t] = 1; }
    else for (var i = 0; i < ES.pats.length && out == null; i++) {
      var p = ES.pats[i], m = p.rx.exec(t);
      if (!m) continue;
      var vals = {};
      p.names.forEach(function (n, j) { vals[n] = m[j + 1] in ES.exact ? ES.exact[m[j + 1]] : m[j + 1]; });
      out = p.es.replace(/\{(\w+)\}/g, function (x, n) { return n in vals ? vals[n] : x; });
      if (HARVEST) window.FEWS_HITS[p.en] = 1;
      ES.outs[out] = 1;
    }
    if (out == null) { miss(t, where); return s; }
    var str = String(s);
    return /^\s*/.exec(str)[0] + out + /\s*$/.exec(str)[0];   // keep the spacing around it
  }
  var SKIP = { SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, TEXTAREA: 1, CODE: 1, PRE: 1 };
  var ATTRS = ["title", "aria-label", "placeholder", "alt"];
  function noTr(el) { return el.closest && el.closest('[translate="no"],.notranslate'); }
  function where(el) {
    for (var e = el; e && e.nodeType === 1; e = e.parentNode) if (e.id) return "#" + e.id;
    return el && el.nodeName ? el.nodeName.toLowerCase() : "";
  }
  function trAttrs(el) {
    if (!el.getAttribute || noTr(el)) return;
    ATTRS.forEach(function (a) {
      var v = el.getAttribute(a);
      if (v && /[A-Za-z]/.test(v)) { var t = tr(v, where(el) + " @" + a); if (t !== v) el.setAttribute(a, t); }
    });
    if (el.nodeName === "INPUT" && /^(button|submit|reset)$/i.test(el.type) && el.value) { var t = tr(el.value, where(el)); if (t !== el.value) el.value = t; }
  }
  function trNode(n) {
    if (n.nodeType === 3) {
      var p = n.parentNode, v = n.nodeValue;
      if (!p || SKIP[p.nodeName] || !/[A-Za-z]/.test(v) || noTr(p)) return;
      var t = tr(v, where(p));
      if (t !== v) n.nodeValue = t;
      return;
    }
    if (n.nodeType !== 1 || SKIP[n.nodeName]) return;
    if (n.getAttribute("translate") === "no" || (n.classList && n.classList.contains("notranslate"))) return;
    trAttrs(n);
    for (var c = n.firstChild; c; c = c.nextSibling) trNode(c);
  }
  var observing = false;
  function startSpanish() {
    if (LANG !== "es") return;
    trNode(document.documentElement);
    document.documentElement.classList.remove("fews-es-wait");
    if (observing || !window.MutationObserver) return;
    observing = true;
    new MutationObserver(function (list) {
      list.forEach(function (m) {
        if (m.type === "characterData") trNode(m.target);
        else if (m.type === "attributes") trAttrs(m.target);
        else Array.prototype.forEach.call(m.addedNodes, trNode);
      });
    }).observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS.concat(["value"]) });
    // text drawn on graphs (Chart.js and the pages' own level labels): the same table, measured in Spanish too
    var C = window.CanvasRenderingContext2D && CanvasRenderingContext2D.prototype;
    if (C && !C.__fewsEs) {
      C.__fewsEs = true;
      ["fillText", "strokeText", "measureText"].forEach(function (f) {
        var orig = C[f];
        C[f] = function (text) {
          var a = Array.prototype.slice.call(arguments);
          if (typeof text === "string") a[0] = tr(text, "graph");
          return orig.apply(this, a);
        };
      });
    }
  }
  function langSwitch() {   // Español / English in the page header
    if (!langPage || window.self !== window.top && /[?&]embed=1\b/.test(location.search)) return;
    var show = LANG === "es" || L.num("SPANISH_PUBLIC") === 1, el = document.getElementById("fewsLang");
    if (!show) { if (el) el.parentNode.removeChild(el); return; }
    var wrap = document.querySelector("header .wrap") || document.querySelector("header .hrow") || document.querySelector("body > header");
    if (el || !wrap) return;
    var to = LANG === "es" ? "en" : "es", a = document.createElement("a");
    a.id = "fewsLang"; a.className = "notranslate"; a.setAttribute("translate", "no"); a.lang = to;
    a.innerHTML = to === "es" ? '<span class="l">Español</span><span class="s">ES</span>' : '<span class="l">English</span><span class="s">EN</span>';
    a.setAttribute("aria-label", to === "es" ? "Ver en español" : "View in English");
    var q = location.search.replace(/([?&])(lang|draft|harvest)=[^&]*/g, "$1").replace(/[?&]+$/, "").replace(/^\?&+/, "?").replace(/&&+/g, "&");
    a.href = location.pathname + (q ? q + "&" : "?") + "lang=" + to + location.hash;
    var st = document.createElement("style");
    st.textContent = "#fewsLang{flex:none;margin-left:10px;color:#fff;font-size:13px;font-weight:700;text-decoration:none;border:1px solid rgba(255,255,255,.6);" +
      "border-radius:999px;padding:3px 10px;white-space:nowrap}#fewsLang:hover{background:rgba(255,255,255,.15)}" +
      "#fewsLang .s{display:none}@media(max-width:520px){#fewsLang{margin-left:6px;padding:3px 7px}#fewsLang .l{display:none}#fewsLang .s{display:inline}}" +
      "@media(max-width:420px){#fewsLang{margin-left:auto}}";
    document.head.appendChild(st);
    wrap.appendChild(a);
  }

  /* NOAA's 2-day projection (ofs_water_level), corrected by its recent record at each gauge (staff, 2026-11-10;
     PROJ_BIAS_CORRECT in settings.csv). The data job compares each day's projected highest water (made the evening
     before) with what the gauge measured, over the past PROJ_BIAS_DAYS days (tide_offset.json "proj_bias", from
     tide_tracker.json). Early Nov 2026 it ran about 0.6 ft high at Redwood City and 0.9 ft low at Monterey. With at least
     5 days of record and a bias of 0.1 ft or more, the projection is shifted by it; past PROJ_BIAS_MAX_FT the projection
     isn't used at all (the page falls back to the tide table plus the recent offset). Pages call
     LK.fixModel(points, stationId) on the projection as it arrives; it resolves to the corrected points (or [] when not
     used), within a few seconds even if tide_offset.json is slow. points.bias = the correction applied (ft). */
  var BIAS = null;
  function biasData() {
    if (!BIAS) BIAS = fetch("https://raw.githubusercontent.com/OneShorelineSMC/oneshorelinefews/data/tide_offset.json?t=" + Math.floor(Date.now() / 3.6e6), { cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : {}; }).then(function (j) { return (j && j.proj_bias) || {}; }).catch(function () { return {}; });
    return BIAS;
  }
  function fixModel(points, id) {
    points = points || [];
    if (!points.length || L.num("PROJ_BIAS_CORRECT") !== 1) return Promise.resolve(points);
    var wait = new Promise(function (res) { setTimeout(function () { res(null); }, 4000); });
    return Promise.race([biasData(), wait]).then(function (all) {
      var b = all && all[id];
      if (!b || typeof b.ft !== "number" || !(b.n >= 5) || Math.abs(b.ft) < 0.1) return points;
      if (Math.abs(b.ft) > L.num("PROJ_BIAS_MAX_FT")) { var none = []; none.skipped = b.ft; return none; }
      var out = points.map(function (p) { return Object.assign({}, p, { v: Math.round((p.v - b.ft) * 1000) / 1000 }); });
      out.bias = b.ft; out.biasDays = b.n;
      return out;
    });
  }
  function modelBias(id) { return biasData().then(function (all) { return (all || {})[id] || null; }); }

  /* Tide heights (DEM, 2026-11-10). Two ways to show them, chosen by the viewer (Tides page switch; staff, 2026-11-10):
     "mhhw" (default, the public): feet above or below the average high tide (MHHW) at that gauge first, NAVD88 after;
       Redwood City 8.5 ft NAVD88 = "1.5 ft above average high tide (8.5 ft NAVD88)".
     "navd" (technical): the NAVD88 elevation first, MHHW after: "8.5 ft NAVD88 (1.5 ft above average high tide)".
     Chosen with ?heights=navd or ?heights=mhhw in the link (remembered) or LK.setHeightMode(); kept in this browser only.
     tideRel(v, id[, dec]) the main figure in words; tideFt(...) main + (other); tideHTML(...) the same with the other in
     <span class="navd">; tideShort(v, id) "+1.5 ft" or "8.5 ft" (day cards, tight spots); tideAlt(...) the other figure;
     tideUnit(v, id) what the main figure is measured from ("above average high tide" / "NAVD88");
     tideUnits(id) the sentence for notes ("in feet above or below the average high tide there (MHHW, 7.02 ft NAVD88)"). */
  var HMODE = null;
  function heightMode() {
    if (HMODE) return HMODE;
    var q = /[?&]heights=(navd|mhhw)\b/.exec(location.search || "");
    try { if (q) localStorage.setItem("fews_heights", q[1]); HMODE = q ? q[1] : localStorage.getItem("fews_heights"); } catch (e) { HMODE = q ? q[1] : null; }
    if (HMODE !== "navd") HMODE = "mhhw";
    return HMODE;
  }
  function setHeightMode(m) {   // remember it and reload with ?heights= so the link can be shared
    try { localStorage.setItem("fews_heights", m); } catch (e) {}
    var u = new URL(location.href); u.searchParams.set("heights", m); location.href = u.toString();
  }
  function relOf(v, id) { var m = L.mhhw(id); return typeof v === "number" && isFinite(v) && typeof m === "number" ? v - m : null; }
  function relWords(v, id, dec) {
    var d = relOf(v, id), n = dec == null ? 1 : dec;
    if (d == null) return null;
    var a = Math.abs(d).toFixed(n);
    return +a === 0 ? "at the average high tide" : a + " ft " + (d > 0 ? "above" : "below") + " average high tide";
  }
  function navd(v, dec) { return v.toFixed(dec == null ? 1 : dec) + " ft NAVD88"; }
  function tideRel(v, id, dec) { var r = relWords(v, id, dec); return heightMode() === "navd" || r == null ? navd(v, dec) : r; }
  function tideAlt(v, id, dec) { var r = relWords(v, id, dec); return r == null ? "" : heightMode() === "navd" ? r : navd(v, dec); }
  function tideFt(v, id, dec) { var o = tideAlt(v, id, dec); return tideRel(v, id, dec) + (o ? " (" + o + ")" : ""); }
  function tideHTML(v, id, dec) {
    var e = function (t) { return String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;"); }, o = tideAlt(v, id, dec);
    return e(tideRel(v, id, dec)) + (o ? ' <span class="navd" style="font-size:0.85em;font-weight:400">(' + e(o) + ")</span>" : "");
  }
  function tideShort(v, id, dec) {
    var d = relOf(v, id), n = dec == null ? 1 : dec;
    if (d == null || heightMode() === "navd") return v.toFixed(n) + " ft";
    var a = Math.abs(d).toFixed(n);
    return +a === 0 ? "0 ft" : (d > 0 ? "+" : "\u2212") + a + " ft";
  }
  function tideUnit(v, id) {
    if (heightMode() === "navd") return "NAVD88";
    var d = relOf(v, id);
    return (d == null ? "" : d >= 0.05 ? "above" : d <= -0.05 ? "below" : "at") + " average high tide";
  }
  function tideUnits(id) {
    var m = L.mhhw(id), ms = typeof m === "number" ? m.toFixed(2) : "?";
    return heightMode() === "navd" ? "in feet NAVD88 (the average high tide there, MHHW, is " + ms + " ft)"
      : "in feet above or below the average high tide there (MHHW, " + ms + " ft NAVD88)";
  }

  /* Creek data during a storm (staff, 2026-11-18: San Bruno and Belmont are flashy). raw.githubusercontent.com caches a
     file for 5 minutes whatever the address; GitHub's API serves the same file with a 1-minute cache. So while the data
     job is in storm mode (creeks.json "fast_mode"), pages read it through the API and check every minute; if the API
     refuses (60 reads an hour per internet address) they go back to the ordinary address for 15 minutes. A file older
     than the one the page already has is never shown. */
  var DATA_RAW = "https://raw.githubusercontent.com/OneShorelineSMC/oneshorelinefews/data/",
    DATA_API = "https://api.github.com/repos/OneShorelineSMC/oneshorelinefews/contents/", apiOffUntil = 0;
  function getData(name, fast) {
    var raw = function () { return fetch(DATA_RAW + name + "?t=" + Date.now(), { cache: "no-store" }).then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }); };
    if (!fast || Date.now() < apiOffUntil) return raw();
    return fetch(DATA_API + name + "?ref=data", { cache: "no-store", headers: { Accept: "application/vnd.github.raw+json" } })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .catch(function () { apiOffUntil = Date.now() + 15 * 60000; return raw(); });
  }
  function stormy(d) { return !!(d && d.fast_mode && d.fast_mode.length); }
  function newer(a, b) { return !b || !a || String(a.generated || "") >= String(b.generated || ""); }   // a is at least as new as b

  /* San Bruno Creek's Bay tide (staff 2026-11-21): no NOAA gauge sits at San Bruno, so its tide is the three nearest
     gauges weighted by distance, the way its flood threshold (8.9 ft, last January's King Tide) was worked out: San
     Francisco 9414290, Alameda 9414750 and Redwood City 9414523, SB_TIDE_W_SF / _ALA / _RWC (scaled to add up to 1).
     Checked on Jan 3, 2026: the measured tides blended this way peak at 8.93 ft at 11:00 AM. blend() pairs the gauges'
     6-minute series time by time (within tolMin minutes; every gauge needed); blendHighs() pairs each high tide with the
     others' nearest one (within 2.5 hours) and blends height and time. THRESHOLDS_BASIS.md §4f. */
  var SB_IDS = ["9414290", "9414750", "9414523"], SB_KEYS = ["SB_TIDE_W_SF", "SB_TIDE_W_ALA", "SB_TIDE_W_RWC"];
  function nearest(b, t, tol) {
    var lo = 0, hi = b.length - 1;
    while (lo < hi) { var m = (lo + hi) >> 1; if (b[m].t < t) lo = m + 1; else hi = m; }
    var q = [b[lo], b[lo - 1]].filter(Boolean).sort(function (x, y) { return Math.abs(x.t - t) - Math.abs(y.t - t); })[0];
    return q && Math.abs(q.t - t) <= tol ? q : null;
  }
  function blend(arrs, ws, tolMin) {
    var tol = (tolMin || 3) * 60000;
    if (!arrs.length || arrs.some(function (a) { return !a || !a.length; })) return [];
    var out = [];
    arrs[0].forEach(function (p) {
      var v = 0;
      for (var k = 0; k < arrs.length; k++) { var q = k ? nearest(arrs[k], p.t, tol) : p; if (!q) return; v += ws[k] * q.v; }
      out.push({ t: p.t, v: v });
    });
    return out;
  }
  function blendHighs(arrs, ws) {
    if (!arrs.length || arrs.some(function (a) { return !a || !a.length; })) return [];
    var out = [];
    arrs[0].forEach(function (p) {
      var t = 0, v = 0;
      for (var k = 0; k < arrs.length; k++) {
        var q = null; if (k) arrs[k].forEach(function (x) { if (Math.abs(x.t - p.t) <= 9e6 && (!q || Math.abs(x.t - p.t) < Math.abs(q.t - p.t))) q = x; }); else q = p;
        if (!q) return; t += ws[k] * q.t; v += ws[k] * q.v;
      }
      out.push({ t: Math.round(t), v: v, type: "H" });
    });
    return out;
  }
  /* Pages use the station id "sb" for San Bruno Creek's blended tide (staff 2026-11-21): LK.station("sb") / LK.mhhw("sb")
     give its name and blended MHHW, tideId(creek) gives "sb" for San Bruno and the creek's NOAA gauge otherwise, and
     sbCompose(parts) blends the three gauges' loaded series ({pred, obs, ofs, tOfs, highs}, in SB_IDS order) into one.
     creeks.csv keeps Alameda as San Bruno's tide_station for the data job, which uses no tide for San Bruno. */
  function tideId(c) { return c && c.id === "sanbruno" && c.tide ? "sb" : c ? c.tide : null; }
  function sbStation() { return { id: "sb", name: L.text("sb_tide_name") || "San Bruno blended", mhhw: sbTide().mhhw, blend: true }; }
  function sbCompose(parts) {
    var w = sbTide().w, col = function (k) { return parts.map(function (p) { return p && p[k]; }); };
    var ofsOK = parts.every(function (p) { return p && p.ofs && p.ofs.length; });
    return { pred: blend(col("pred"), w), obs: blend(col("obs"), w), highs: blendHighs(col("highs"), w),
      ofs: ofsOK ? blend(col("ofs"), w) : null, tOfs: ofsOK ? Math.min.apply(null, col("tOfs").map(function (t) { return t || 0; })) : 0 };
  }
  /* An estimate (tide table + the recent offset) far enough above the flood level, soon enough, is "Flood level likely"
     rather than "Possible flood level" (staff 2026-11-21): TIDE_LIKELY_MARGIN_FT above the level, within TIDE_LIKELY_DAYS.
     Checked on this season at Redwood City (Oct 1 - Nov 21, 2026): 3 to 6 days ahead, the estimate missed the measured
     high by 0.3 ft typically and 0.6 ft at most; every day estimated 0.5 ft or more above 8.5 ft reached it, against
     about 70% of those estimated 0 to 0.5 ft above. THRESHOLDS_BASIS.md §4b. */
  function estLikely(v, red, t, now) {
    var m = L.num("TIDE_LIKELY_MARGIN_FT"), d = L.num("TIDE_LIKELY_DAYS");
    return v != null && isFinite(red) && v >= red + (isNaN(m) ? 0.6 : m) && t - now <= (isNaN(d) ? 7 : d) * 864e5;
  }
  function sbTide() {
    var raw = SB_KEYS.map(function (k) { var w = L.num(k); return w >= 0 ? w : 0; }), sum = raw.reduce(function (a, b) { return a + b; }, 0);
    var w = sum > 0 ? raw.map(function (x) { return x / sum; }) : [1 / 3, 1 / 3, 1 / 3];
    var ms = SB_IDS.map(function (id) { return L.mhhw(id); }), f = L.num("TIDE_FLOOD_FT_SB"), m = L.num("TIDE_MAX_FT_SB");
    return { ids: SB_IDS.slice(), w: w, mhhw: ms.some(function (x) { return x == null; }) ? null : ms.reduce(function (a, x, k) { return a + w[k] * x; }, 0),
      flood: isNaN(f) ? null : f, max: isNaN(m) ? null : m };
  }

  L = window.LOOKUPS = {
    getData: getData, stormy: stormy, blend: blend, blendHighs: blendHighs, sbTide: sbTide, sbCompose: sbCompose, tideId: tideId, estLikely: estLikely, newer: newer, fixModel: fixModel, modelBias: modelBias, tideRel: tideRel, tideFt: tideFt, tideHTML: tideHTML, tideShort: tideShort, tideNavd: navd, tideAbove: relOf,
    tideAlt: tideAlt, tideUnit: tideUnit, tideUnits: tideUnits, heightMode: heightMode, setHeightMode: setHeightMode,
    problems: [], loaded: false,
    num: function (k) { return k in cur.settings ? cur.settings[k] : NaN; },
    station: function (id) { return id === "sb" ? sbStation() : cur.tides[id] || { id: id, name: id, mhhw: null }; },
    mhhw: function (id) { return id === "sb" ? sbTide().mhhw : (cur.tides[id] || {}).mhhw; },
    // Plain text with {name} filled in; callers escape it before putting it in HTML (or use textContent)
    text: function (k, vars) {
      var s = k in cur.text ? cur.text[k] : "";
      return vars ? s.replace(/\{(\w+)\}/g, function (m, n) { return n in vars ? String(vars[n]) : m; }) : s;
    },
    tel: function () { var d = L.text("contact_phone").replace(/\D/g, ""); return d.length === 10 ? "tel:+1" + d : d.length === 11 && d[0] === "1" ? "tel:+" + d : "tel:+16508448310"; },
    onChange: function (fn) { handlers.push(fn); },
    csv: get,   // any lookups/*.csv as rows (e.g. creek_facts.csv for the Creeks page city picker)
    lang: function () { return LANG; },   // "es" or "en" (see "Spanish" above)
    tr: function (s) { return tr(s, "script"); },   // a phrase in the page's language (for text that isn't on the page, e.g. alerts)
    fill: fill,
    ready: null
  };
  reset();
  if (document.readyState !== "loading") fill(); else document.addEventListener("DOMContentLoaded", function () { fill(); });
  fill();
  L.ready = load();
  setInterval(load, RELOAD_MIN * 60000);

  /* Inside another website (an iframe on oneshoreline.org, staff 2026-11-11; 2026-11-12: the menu stays on screen).
     Two ways to embed (snippets in lookups/README.md, "Embedding"):
     - Window (recommended): the iframe is about one screen tall and FEWS scrolls inside it, so the menu works as it does
       on the site itself: the bottom bar on phones, the tab strip held at the top on computers.
     - Fit (?fit=1 in the iframe's address, kept while people move between pages): the iframe grows to the page's full
       height (the page sends {fews_height: px} by postMessage). The website scrolls instead, so the menu can't stay on
       screen; it sits at the top of the page as an ordinary bar.
     Either way, links to other websites open as the whole page. ?embed=1 pages keep hiding the bar. */
  var framed = false;
  try { framed = window.self !== window.top; } catch (e) { framed = true; }
  L.framed = framed;
  var fit = false;
  if (framed) {
    try { if (/[?&]fit=1\b/.test(location.search)) sessionStorage.setItem("fews_fit", "1"); fit = sessionStorage.getItem("fews_fit") === "1"; }
    catch (e) { fit = /[?&]fit=1\b/.test(location.search); }
  }
  L.fit = fit;
  if (framed) {
    document.documentElement.classList.add("framed");
    if (fit) {
      document.documentElement.classList.add("fit");
      var st = document.createElement("style");
      st.textContent = "html.fit body{padding-bottom:12px!important}" +
        "html.fit body>nav{position:static!important;border-top:0!important;border-bottom:1px solid var(--line,#ddd)!important;padding-bottom:0!important}";
      (document.head || document.documentElement).appendChild(st);
    }
    var topLinks = function () {   // links to other websites open as the whole page, not inside the FEWS box
      Array.prototype.forEach.call(document.querySelectorAll('a[href^="http"]'), function (a) { if (a.target !== "_blank") a.target = "_top"; });
    };
    var moveNav = function () {
      var nav = document.querySelector("body > nav");
      if (nav && document.body.firstElementChild !== nav) document.body.insertBefore(nav, document.body.firstElementChild);
    };
    var lastH = 0, tell = function () {
      var b = document.body, cs = getComputedStyle(b);   // the content's height, not the iframe's (scrollHeight is never less than the iframe)
      var h = Math.ceil(b.getBoundingClientRect().height + parseFloat(cs.marginTop) + parseFloat(cs.marginBottom));
      if (Math.abs(h - lastH) < 4) return;
      lastH = h;
      try { window.parent.postMessage({ fews_height: h, fews_page: location.pathname.split("/").pop() || "index.html" }, "*"); } catch (e) {}
    };
    /* "Open full size" (staff, 2026-11-24): inside the website the page is boxed in, so a slim line at the top opens the
       same page, full size, on its own (the GitHub address) in a new tab. Not on ?embed=1 widgets. */
    var popOut = function () {
      if (/[?&]embed=1\b/.test(location.search) || document.getElementById("fewsPop")) return;
      var u = location.href.replace(/([?&])fit=1(&|$)/, function (m, a, b) { return b ? a : ""; }).replace(/[?&]$/, "");
      var bar = document.createElement("div");
      bar.id = "fewsPop";
      bar.setAttribute("style", "display:flex;justify-content:flex-end;align-items:center;gap:8px;padding:5px 12px;font:13px/1.3 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;" +
        "background:var(--card,#fff);border-bottom:1px solid var(--line,#e3e8ee);color:var(--muted,#5d6d80)");
      bar.innerHTML = '<a href="' + u.replace(/"/g, "&quot;") + '" target="_blank" rel="noopener" style="color:var(--link,#0a5587);font-weight:600;text-decoration:none">' +
        'Open full size <span aria-hidden="true">\u2197</span></a>';
      document.body.insertBefore(bar, document.body.firstChild);
    };
    var start = function () {
      popOut();
      topLinks();
      if (window.MutationObserver) new MutationObserver(topLinks).observe(document.body, { childList: true, subtree: true });
      if (!fit) return;
      moveNav(); tell();
      if (window.ResizeObserver) new ResizeObserver(tell).observe(document.body);
      window.addEventListener("load", tell);
      setInterval(tell, 2000);
    };
    if (document.readyState !== "loading") start(); else document.addEventListener("DOMContentLoaded", start);
  }
})();
