# AQPI mosaic radar figures: methodology

OneShoreline Flood Early Warning System (FEWS). Applies to the San Bruno Creek radar figures for the storms of Nov 18, Dec 26 and Dec 28 to 30, 2026 (radar_aqpi_2026-11-18_sanbruno.png, radar_aqpi_2026-12-26_sanbruno.png, radar_aqpi_2026-12-29_sanbruno.png).

## What the figures show

Each figure has six radar scans across the storm's heaviest rain at First Avenue, with a key map on the left. Every scan shows the San Bruno Creek watershed outline, the shoreline, lakes and city limits.

| Storm | Scans (Pacific time) | Heaviest rain at First Avenue (gauge 41102) |
|---|---|---|
| Nov 18 to 19 | 11:20 to 11:54 PM Nov 18 (the night burst) | 0.60 in in 30 min, 11:25 to 11:54 PM |
| Dec 26 | 11:24 to 11:52 AM | 0.72 in in 15 min from 11:29 AM |
| Dec 28 to 30 | 6:42 to 7:08 PM Dec 29 | 0.60 in in 15 min from 6:49 PM; 1.08 in in 1 hr |

What they show:
- **Dec 29:** a band of 50 dBZ or more crosses the whole watershed, west to east, from 6:48 to 7:02 PM.
- **Dec 26:** the strongest echoes stay on the lower watershed and First Avenue; the upper watershed is mostly in lighter rain.
- **Nov 18, night:** mostly 35 to 45 dBZ, with no solid 50 dBZ core.

## Data

- **Source:** the Advanced Quantitative Precipitation Information (AQPI) radar mosaic, published by the Center for Western Weather and Water Extremes (CW3E, UC San Diego) on its AQPI dashboard: https://cw3e.ucsd.edu/tools/observations/aqpi-dashboard/
- **Product:** AQPI_Mosaic, domain SFBayAQPI, variable reflectivity_overlay. About 250 m resolution, built from the AQPI X-band radars and the NWS NEXRAD radars. A new scan every 2 minutes (even minutes); the archive holds past storms.
- **Image address:** `https://cw3e.ucsd.edu/images/reflectivity_overlay/v1/AQPI_Mosaic/SFBayAQPI/<YYYYMMDDHHMM, UTC>/1/reflectivity_overlay__v1__AQPI_Mosaic__SFBayAQPI__<time>__1.png`
- **Image format:** transparent PNG in Web Mercator, corners 36.48588, -121.09782 to 39.50791, -124.04889. Colors are the standard NWS reflectivity scale in 5 dBZ steps, from 5 dBZ (0, 236, 236) to 55 dBZ (220, 0, 0). Half-transparent light gray (231, 231, 231) means no data.
- **Watershed outline:** "SAN BRUNO CREEK" in data/watersheds.geojson in the FEWS repository.
- **Shoreline, lakes and city limits:** U.S. Census TIGERweb (Places, layer 4; Hydrography, layer 1).
- **Times:** image times are UTC and are labeled on the figures in Pacific time.

## How the figures were made

1. Picked the scans from the gauge record: the 15 or 30 minutes of heaviest rain at First Avenue, with scans on either side.
2. Loaded the mosaic images for those times in a browser on the CW3E site and cropped them to the San Bruno area.
3. Drew the watershed outline, shoreline, lakes and city limits over each scan, and added the key map and a color legend.
4. Saved the figure as a PNG.

No values were changed or interpolated. The colors are the radar's own.

## Reading them

- Reflectivity (dBZ) shows how strong the radar echo is, not how much rain fell. As a rough guide, 40 dBZ is heavy rain and 50 dBZ or more is very heavy rain, sometimes with small hail.
- Use the figures for where and when the heaviest rain fell, and how it moved across the watershed. Use the gauges for amounts.
- **Radar rain ran low on Dec 29.** Read from the mosaic's colors, the wettest hour at First Avenue was about 0.5 to 0.7 in, against 1.08 in at the gauge. Over 6:45 to 9:45 PM, AQPI's own rain estimate needed about 1.4 times its value to match the gauges. That factor changes from storm to storm (about 0.95 on Dec 26), so it can't be carried from one storm to another.
- **Sawyer Ridge X-band radar:** AQPI's San Mateo County radar can't see First Avenue or Belmont (both fall in a blocked sector), so these figures use the mosaic, which fills that gap with other radars.
- The radar looks at the air above the ground, so rain can land a little downwind of where an echo appears.

## Terms

CW3E describes the AQPI dashboard products as experimental, for research use, and not intended to support decision-making operations. OneShoreline uses them after the fact, to check gauge readings and explain storms, not for warnings. CW3E knows OneShoreline uses the data.

Prepared Dec 31, 2026 for the FEWS Storm Tracker exports.
