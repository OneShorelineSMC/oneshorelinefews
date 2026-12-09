/* Collect every phrase the public pages show that has no row in lookups/spanish.csv yet (staff, 2026-12-09).

   Opens each public page with ?lang=es&harvest=1 (lookups.js, "Spanish"), twice: once with the live data, and once as a
   storm (the creeks' statuses raised and four made-up NWS alerts), so the storm wording is collected on a dry day too.
   Every tab and expander is opened. Phrases that already have a row count as seen; the rest are new.
   Writes {"misses": {phrase: {n, pages, where}}, "hits": [rows seen]} for scripts/spanish_phrases.py.

   Usage: node scripts/spanish_harvest.js SITE_URL OUT.json [lookups/spanish.csv]
     SITE_URL: the site, e.g. https://oneshorelinesmc.github.io/oneshorelinefews/ (or a local copy, http://localhost:8000/)
   Needs Playwright (npm i playwright; npx playwright install chromium). The workflow .github/workflows/spanish.yml runs it. */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const [SITE, OUT, CSV_PATH] = process.argv.slice(2);
if (!SITE || !OUT) { console.error('usage: node scripts/spanish_harvest.js SITE_URL OUT.json [lookups/spanish.csv]'); process.exit(2); }
const BASE = SITE.endsWith('/') ? SITE : SITE + '/';
const ROOT = path.dirname(__dirname);
const DATA = 'https://raw.githubusercontent.com/OneShorelineSMC/oneshorelinefews/data/';

function parseCSV(s) {
  s = String(s).replace(/^﻿/, '');
  const rows = []; let row = [], f = '', q = false;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (q) { if (ch === '"') { if (s[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += ch; }
    else if (ch === '"') q = true;
    else if (ch === ',') { row.push(f); f = ''; }
    else if (ch === '\n' || ch === '\r') { if (ch === '\r' && s[i + 1] === '\n') i++; row.push(f); rows.push(row); row = []; f = ''; }
    else f += ch;
  }
  if (f !== '' || row.length) { row.push(f); rows.push(row); }
  const head = (rows.shift() || []).map(h => h.trim().toLowerCase());
  return rows.filter(r => r.some(x => x.trim())).map(r => Object.fromEntries(head.map((h, j) => [h, (r[j] || '').trim()])));
}
const q = s => '"' + String(s).replace(/"/g, '""') + '"';

// every known phrase stands in for itself, marked «…», so the page shows what it already matches and the rest is new
const known = new Set();
if (CSV_PATH && fs.existsSync(CSV_PATH)) parseCSV(fs.readFileSync(CSV_PATH, 'utf8')).forEach(r => r.english && known.add(r.english));
parseCSV(fs.readFileSync(path.join(ROOT, 'lookups/display_text.csv'), 'utf8')).forEach(r => {
  if (r.text && !/^(url_|contact_phone$|contact_email$)/.test(r.key)) known.add(r.text.replace(/\s+/g, ' ').trim());
});
const SEED = 'english,spanish,checked_by\r\n' + [...known].map(e => q(e) + ',' + q('«' + e + '»') + ',').join('\r\n') + '\r\n';

// the storm run: raise four creeks' statuses (creeks.json) and show four NWS alerts
function stormCreeks(d) {
  const gen = d.generated, S = {
    colma: ['likely', 3, [{ code: 'why_warning' }], 'fast', 3],
    sanbruno: ['ready', 2, [{ code: 'why_watch', rising_fast: true }, { code: 'why_rain', rain: 2, time: gen }], 'fast', 2],
    belmont: ['alert', 1, [{ code: 'why_monitoring', rising: true }], 'rising', 1],
    atherton: ['offline', 0, [{ code: 'why_gauge_offline' }], 'steady', 0]
  };
  (d.creeks || []).forEach(c => {
    const s = S[c.id]; if (!s || !c.status) return;
    Object.assign(c.status, { key: s[0], level: s[1], level_name: { 3: 'Flood Warning', 2: 'Flood Watch', 1: 'Flood Monitoring' }[s[1]] || null, reasons: s[2], since: gen, prev: 'none' });
    c.status.trend = { trend: s[3], ft_per_hr: s[3] === 'fast' ? 1.4 : 0.3, window_min: 60 };
    if (c.status.rain) Object.assign(c.status.rain, { level: s[4], now: s[4] > 0 });
  });
  return d;
}
function stormAlerts() {
  const now = Date.now(), iso = t => new Date(t).toISOString().replace('.000Z', '+00:00');
  const f = (event, sev, area, hrs) => ({ properties: { id: 'x' + event, event, headline: event + ' issued by NWS San Francisco CA', severity: sev, urgency: 'Expected', certainty: 'Likely', areaDesc: area,
    affectedZones: ['https://api.weather.gov/zones/forecast/CAZ508', 'https://api.weather.gov/zones/county/CAC081'], geocode: { UGC: ['CAZ508', 'CAC081'], SAME: ['006081'] },
    sent: iso(now - 3600e3), effective: iso(now - 3600e3), onset: iso(now - 3600e3), expires: iso(now + hrs * 3600e3), ends: iso(now + hrs * 3600e3), status: 'Actual', messageType: 'Alert',
    senderName: 'NWS San Francisco CA', description: '* WHAT...Flooding caused by excessive rainfall continues.\n\n* WHERE...San Mateo County.\n\n* WHEN...Until 4 PM PST.', instruction: '', parameters: {} } });
  return { type: 'FeatureCollection', features: [f('Flood Warning', 'Severe', 'San Mateo, CA', 5), f('Flood Watch', 'Moderate', 'San Francisco Peninsula Coast', 18),
    f('Coastal Flood Advisory', 'Minor', 'San Francisco Bay Shoreline', 26), f('High Surf Warning', 'Severe', 'San Francisco Peninsula Coast', 34)] };
}

(async () => {
  const b = await chromium.launch(), misses = {}, hits = new Set();
  const creeks = await (await fetch(DATA + 'creeks.json')).json().catch(() => null);
  const sites = creeks ? [...new Set((creeks.creeks || []).concat(creeks.creeks_preview || []).flatMap(c => (c.stages || []).map(s => s.number)).filter(Boolean))].slice(0, 8) : [];
  const ids = creeks ? (creeks.creeks || []).map(c => c.id) : [];
  const pages = ['index.html', 'Creeks.html', 'Creeks.html#about', 'Tides.html', 'Tides.html?side=coast', 'SiteMap.html']
    .concat(ids.map(id => 'Creeks.html#' + id)).concat(sites.map(n => 'Gauge.html?site=' + encodeURIComponent(n)));
  for (const storm of [false, true]) {
    const ctx = await b.newContext({ viewport: { width: 1100, height: 1400 }, timezoneId: 'America/Los_Angeles', locale: 'en-US' });
    await ctx.route(/lookups\/spanish\.csv/, r => r.fulfill({ body: SEED, contentType: 'text/csv; charset=utf-8' }));
    if (storm && creeks) {
      const body = JSON.stringify(stormCreeks(JSON.parse(JSON.stringify(creeks))));
      await ctx.route(/(raw\.githubusercontent\.com\/OneShorelineSMC\/oneshorelinefews\/data\/|api\.github\.com\/repos\/OneShorelineSMC\/oneshorelinefews\/contents\/)(creeks|sanbruno)\.json/,
        r => r.fulfill({ body, contentType: 'application/json' }));
      await ctx.route(/api\.weather\.gov\/alerts/, r => r.fulfill({ body: JSON.stringify(stormAlerts()), contentType: 'application/geo+json' }));
    }
    for (const pg of pages) {
      const p = await ctx.newPage(), errs = [];
      p.on('pageerror', e => errs.push(e.message));
      const [bare, hash] = pg.split('#');
      await p.goto(BASE + bare + (bare.includes('?') ? '&' : '?') + 'lang=es&draft=1&harvest=1' + (hash ? '#' + hash : ''), { waitUntil: 'load', timeout: 60000 }).catch(e => errs.push(e.message));
      await p.waitForTimeout(8000);
      await p.evaluate(async () => {
        const sleep = ms => new Promise(r => setTimeout(r, ms));
        for (const d of document.querySelectorAll('details')) d.open = true;
        for (const t of document.querySelectorAll('[role=tab], button[data-tab], .tabs button')) { try { t.click(); await sleep(700); } catch (e) {} }
      }).catch(() => {});
      await p.waitForTimeout(2000);
      const got = await p.evaluate(() => ({ m: window.FEWS_MISSES || null, h: Object.keys(window.FEWS_HITS || {}) })).catch(() => ({ m: null, h: [] }));
      if (!got.m) errs.push('no FEWS_MISSES (is the new lookups.js on the site?)');
      for (const [t, v] of Object.entries(got.m || {})) { const k = misses[t] || (misses[t] = { n: 0, pages: [], where: v.where }); k.n += v.n; if (!k.pages.includes(bare.split('?')[0])) k.pages.push(bare.split('?')[0]); }
      got.h.forEach(e => hits.add(e));
      console.log((storm ? 'storm ' : 'live  ') + pg + ': ' + Object.keys(got.m || {}).length + ' new' + (errs.length ? ' · ' + errs.slice(0, 2).join(' | ') : ''));
      await p.close();
    }
    await ctx.close();
  }
  fs.writeFileSync(OUT, JSON.stringify({ misses, hits: [...hits] }));
  await b.close();
})();
