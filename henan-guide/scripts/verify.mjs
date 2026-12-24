#!/usr/bin/env node
// Real-Chrome (Puppeteer + SwiftShader) acceptance suite for the single-file offline map.
// All interactions are real input events (mouse / wheel / touch); no internal select() helper is called.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';
import puppeteer from 'puppeteer-core';
import sharp from 'sharp';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const DIST_HTML = path.join(ROOT, 'dist', 'henan-3d-travel-map.html');
const VERIFY = path.join(ROOT, 'verify');
const ART = path.join(VERIFY, 'artifacts');
const HIST = path.join(VERIFY, 'failed-history');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
for (const d of [ART, HIST]) fs.mkdirSync(d, { recursive: true });
const LOG = path.join(VERIFY, 'verify-progress.log');
const sha256 = b => crypto.createHash('sha256').update(b).digest('hex');
const nowIso = () => new Date().toISOString();
const sleep = ms => new Promise(r => setTimeout(r, ms));
function log() {
  const line = '[' + new Date().toISOString().slice(11, 19) + '] ' + Array.from(arguments).join(' ');
  try { fs.appendFileSync(LOG, line + '\n', 'utf8'); } catch (e) {}
  console.log(line);
}
if (!fs.existsSync(DIST_HTML)) { console.error('missing ' + DIST_HTML); process.exit(2); }
const htmlBufStart = fs.readFileSync(DIST_HTML);
const htmlShaStart = sha256(htmlBufStart);
const HTML_URL = pathToFileURL(DIST_HTML).href;
log('verify start; html bytes=' + htmlBufStart.length + ' sha256=' + htmlShaStart);

function watch(page, name) {
  const bucket = { name, requests: [], externalRequests: [], requestFailed: [], pageErrors: [], consoleErrors: [], consoleWarnings: [] };
  page.on('request', req => {
    const u = req.url();
    bucket.requests.push(u.slice(0, 220));
    if (/^https?:/i.test(u) || /^\/\//.test(u) || /^wss?:/i.test(u)) bucket.externalRequests.push({ url: u.slice(0, 300), resourceType: req.resourceType() });
  });
  page.on('requestfailed', req => {
    const f = req.failure();
    bucket.requestFailed.push({ url: req.url().slice(0, 220), error: f ? f.errorText : 'unknown' });
  });
  page.on('pageerror', err => bucket.pageErrors.push(String((err && err.stack) || err).slice(0, 800)));
  page.on('console', msg => {
    const t = msg.type();
    if (t === 'error') bucket.consoleErrors.push(msg.text().slice(0, 600));
    else if (t === 'warning') bucket.consoleWarnings.push(msg.text().slice(0, 300));
  });
  return bucket;
}
const READY_FN = () => { const m = window.__henanMap; return !!(m && m.getState && m.getState().ready); };
async function waitReady(page, timeout) {
  await page.waitForFunction(READY_FN, { timeout: timeout || 300000, polling: 400 });
  try { await page.waitForFunction(() => !document.getElementById('loading'), { timeout: 25000, polling: 250 }); } catch (e) { log('note: loading overlay still present (non-fatal)'); }
}
const getState = page => page.evaluate(() => window.__henanMap.getState());
async function waitState(page, expr, timeout) {
  await page.waitForFunction(code => { const s = window.__henanMap.getState(); try { return !!(new Function('s', 'return (' + code + ')')(s)); } catch (e) { return false; } }, { timeout: timeout || 15000, polling: 80 }, expr);
}
async function waitSettled(page, timeout) {
  await page.waitForFunction(() => window.__henanMap.cameraSettled(), { timeout: timeout || 40000, polling: 120 });
  await sleep(120);
}
async function realClickEl(page, selector) {
  const info = await page.evaluate(sel => {
    const el = document.querySelector(sel);
    if (!el) return { found: false };
    try { el.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' }); } catch (e) { try { el.scrollIntoView(); } catch (e2) {} }
    const r = el.getBoundingClientRect();
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    const hit = document.elementFromPoint(x, y);
    const hitOk = !!(hit && (hit === el || el.contains(hit) || hit.contains(el)));
    return { found: true, x: Math.round(x), y: Math.round(y), w: r.width, h: r.height, hitOk, hitEl: hit ? (hit.id || hit.className || hit.tagName) : null };
  }, selector);
  if (!info.found) return { ok: false, error: 'not found: ' + selector };
  await page.mouse.move(info.x, info.y, { steps: 3 });
  await sleep(50);
  await page.mouse.down();
  await sleep(35);
  await page.mouse.up();
  return { ok: info.hitOk !== false, selector, ...info };
}
async function ready(page) {
  await waitReady(page, 300000);
  await waitSettled(page, 40000);
}
const DOM_INFO = async () => {
  const d = document.getElementById('detail');
  const txt = d.innerText || '';
  const img = d.querySelector('.d-photo img');
  const decode = { hasImg: !!img, complete: false, naturalWidth: 0, naturalHeight: 0, decodeOk: false, srcPrefix: '', srcLen: 0 };
  if (img) {
    decode.complete = !!img.complete; decode.naturalWidth = img.naturalWidth; decode.naturalHeight = img.naturalHeight;
    decode.srcPrefix = (img.src || '').slice(0, 32); decode.srcLen = (img.src || '').length;
    try { await img.decode(); decode.decodeOk = img.naturalWidth >= 400 && img.naturalHeight > 0; } catch (e) { decode.decodeOk = false; }
  }
  const K = Array.from(d.querySelectorAll('.d-prac dt')).map(x => (x.textContent || '').trim());
  const V = Array.from(d.querySelectorAll('.d-prac dd')).map(x => (x.textContent || '').trim());
  const warnboxes = Array.from(d.querySelectorAll('.warnbox')).map(x => ({ cls: x.className, text: (x.textContent || '').slice(0, 200) }));
  return {
    className: d.className,
    title: ((d.querySelector('.d-head h2') || {}).textContent || '').trim(),
    ord: ((d.querySelector('.d-head .ord') || {}).textContent || '').trim(),
    highlights: d.querySelectorAll('.d-list:not(.tips) li').length,
    tips: d.querySelectorAll('.d-list.tips li').length,
    practicalKeys: K, practicalVals: V,
    kvCount: d.querySelectorAll('.d-kv dt').length,
    sourceLinks: d.querySelectorAll('.d-src .url').length,
    img: decode, warnboxes,
    hasRedWarnbox: warnboxes.some(w => /red/.test(w.cls)),
    textHasDisclaimer: txt.includes('动态信息免责声明') && txt.includes('以官方当日公告为准'),
    textHasLicenseBlock: txt.includes('照片来源与许可') && txt.includes('Wikimedia Commons'),
    textHasUnconfirmedWarn: txt.includes('授权未确认'),
    textHasOpenLicenseMark: txt.includes('Commons 页面标注的开放许可'),
    textHasChecked: txt.includes('已核验：'),
    textLen: txt.length
  };
};
async function neutralCanvasPoint(page) {
  return page.evaluate(() => {
    const W = window.innerWidth, H = window.innerHeight;
    const c = document.getElementById('scene');
    const pins = window.__henanMap.pinsScreen();
    const cands = [[0.50, 0.84], [0.44, 0.78], [0.60, 0.74], [0.38, 0.66], [0.56, 0.62], [0.47, 0.55], [0.62, 0.50], [0.40, 0.45]];
    for (const [fx, fy] of cands) {
      const x = Math.round(W * fx), y = Math.round(H * fy);
      if (W > 900 && x < 340) continue;
      if (W > 900 && x > W - 450) continue;
      if (y < 70 || y > H - 20) continue;
      const e = document.elementFromPoint(x, y);
      if (e !== c) continue;
      let near = false;
      for (const p of pins) if (p.inView && Math.hypot(p.x - x, p.y - y) < 80) near = true;
      if (!near) return { ok: true, x, y };
    }
    return { ok: false };
  });
}
// ---------------- report scaffolding ----------------
const report = {
  generatedAt: nowIso(), tool: 'scripts/verify.mjs', node: process.version,
  htmlPath: DIST_HTML, htmlBytes: htmlBufStart.length,
  htmlSha256Start: htmlShaStart, htmlSha256End: null, shaMatched: null,
  chrome: { executablePath: CHROME, version: null, args: [] },
  checks: {}, artifacts: {}
};
const mkBucket = () => ({ name: '', requests: [], externalRequests: [], requestFailed: [], pageErrors: [], consoleErrors: [], consoleWarnings: [] });
const bucketMain = mkBucket(), bucketIframe = mkBucket(), bucketMobile = mkBucket();
const browserArgs = [
  '--no-sandbox', '--disable-setuid-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--use-gl=angle',
  '--enable-webgl', '--ignore-gpu-blocklist', '--disable-gpu-sandbox', '--allow-file-access-from-files',
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows',
  '--no-first-run', '--no-default-browser-check', '--mute-audio'
];
report.chrome.args = browserArgs;
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, defaultViewport: { width: 1440, height: 900, deviceScaleFactor: 1 }, protocolTimeout: 600000, args: browserArgs });
report.chrome.version = await browser.version();
log('chrome ' + report.chrome.version);

try {
  // ================= A. load + 20 stations =================
  const page = await browser.newPage();
  Object.assign(bucketMain, watch(page, 'main'));
  page.setDefaultTimeout(90000);
  const tLoad0 = Date.now();
  await page.goto(HTML_URL, { waitUntil: 'load', timeout: 120000 });
  await waitReady(page);
  const tReady = Date.now();
  const initial = await getState(page);
  const dataCheck = await page.evaluate(() => {
    const D = window.__HENAN_DATA__;
    const st = D.stations || [];
    const req = ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'];
    return {
      stations: st.length,
      allHavePhotoDataUri: st.every(s => s.photo && /^data:image\/jpeg;base64,/.test(s.photo.dataUri || '')),
      allPhotoWidth400: st.every(s => s.photo && s.photo.width >= 400),
      allChecked: st.every(s => s.photo && s.photo.checked === true),
      allPractical6: st.every(s => s.practical && req.every(k => s.practical[k] && /参考|官方/.test(s.practical[k]))),
      minHighlights: Math.min.apply(null, st.map(s => s.highlights.length)),
      minTips: Math.min.apply(null, st.map(s => s.tips.length)),
      unconfirmed: st.filter(s => s.photo.licenseStatus !== 'open-confirmed').map(s => s.id),
      unchecked: st.filter(s => !s.photo.checked).map(s => s.id),
      notices: (D.notices || []).length,
      terrain: D.geo.terrain.w + 'x' + D.geo.terrain.h,
      osmCounts: { water: D.geo.osm.water.length, waterway: D.geo.osm.waterway.length, park: D.geo.osm.park.length, place: (D.geo.osm.meta.place || []).length, peak: (D.geo.osm.meta.peak || []).length, waterName: (D.geo.osm.meta.waterName || []).length },
      geoWeb: { provincePolygons: D.geo.geoWeb.province.polygons.length, cities: D.geo.geoWeb.cities.length }
    };
  });
  report.checks.load = { pass: initial.ready === true && initial.counts && initial.counts.stations === 20, loadMs: tReady - tLoad0, state: initial, url: HTML_URL, dataCheck };
  log('A load ms=' + (tReady - tLoad0) + ' stations=' + initial.counts.stations + ' allChecked=' + dataCheck.allChecked);

  const stationResults = [];
  const stationCount = await page.evaluate(() => window.__HENAN_DATA__.stations.length);
  for (let i = 0; i < stationCount; i++) {
    const meta = await page.evaluate(idx => {
      const s = window.__HENAN_DATA__.stations[idx];
      return { id: s.id, order: s.order, name: s.name, pw: s.photo.width, ph: s.photo.height, lic: s.photo.licenseShort, ls: s.photo.licenseStatus, warn: s.photo.licenseWarning || null, checked: s.photo.checked };
    }, i);
    const click = await realClickEl(page, '#stationList .st-item[data-id="' + meta.id + '"]');
    let activeOk = false;
    try { await page.waitForFunction(id => window.__henanMap.getState().activeId === id, { timeout: 8000, polling: 60 }, meta.id); activeOk = true; } catch (e) {}
    let imgLoaded = false;
    try { await page.waitForFunction(() => { const im = document.querySelector('#detail .d-photo img'); return !!(im && im.complete && im.naturalWidth >= 400); }, { timeout: 15000, polling: 100 }); imgLoaded = true; } catch (e) {}
    const dom = await page.evaluate(DOM_INFO);
    const extra = await page.evaluate(() => {
      const d = document.getElementById('detail');
      const h3 = Array.from(d.querySelectorAll('.d-sec h3')).map(x => x.innerText);
      const noteText = Array.from(d.querySelectorAll('.d-note')).map(x => x.textContent || '').join(' ');
      const act = document.querySelector('#stationList .st-item.active');
      return { sections: h3, noteText, activeEl: act ? act.dataset.id : null };
    });
    const keyOk = dom.practicalKeys.length === 6 && ['门票', '预约', '开放时间', '交通', '最佳季节', '建议时长'].every(k => dom.practicalKeys.indexOf(k) >= 0);
    const valsOk = dom.practicalVals.length === 6 && dom.practicalVals.every(v => v && /参考|官方/.test(v));
    const imgOk = dom.img.decodeOk && dom.img.naturalWidth >= 400 && dom.img.naturalWidth === meta.pw && dom.img.naturalHeight === meta.ph && dom.img.srcPrefix.startsWith('data:image/jpeg;base64,');
    const licConsistent = meta.ls === 'open-confirmed' ? (dom.textHasOpenLicenseMark && !dom.textHasUnconfirmedWarn) : (dom.textHasUnconfirmedWarn && dom.hasRedWarnbox);
    const passed = !!(click.ok && activeOk && imgLoaded && dom.className === '' && dom.title === meta.name && dom.highlights >= 5 && dom.tips >= 3 && keyOk && valsOk && imgOk && dom.textHasDisclaimer && dom.textHasLicenseBlock && dom.textHasChecked && licConsistent && extra.activeEl === meta.id && dom.sourceLinks >= 1 && extra.noteText.includes('官方当日公告为准'));
    stationResults.push({
      id: meta.id, order: meta.order, name: meta.name, pass: passed,
      click: { ok: click.ok, at: click.x + ',' + click.y, hitOk: click.hitOk },
      activeIdAfter: activeOk ? meta.id : null,
      detail: { title: dom.title, ord: dom.ord, highlights: dom.highlights, tips: dom.tips, practicalKeys: dom.practicalKeys, practicalValsOk: valsOk, kvCount: dom.kvCount, sourceLinks: dom.sourceLinks, sections: extra.sections, textLen: dom.textLen },
      photo: { naturalWidth: dom.img.naturalWidth, naturalHeight: dom.img.naturalHeight, decodeOk: dom.img.decodeOk, srcPrefix: dom.img.srcPrefix, dataUriLen: dom.img.srcLen, manifestW: meta.pw, manifestH: meta.ph, license: meta.lic, licenseStatus: meta.ls, licenseWarning: meta.warn, checkedInData: meta.checked },
      ui: { hasDisclaimer: dom.textHasDisclaimer, hasLicenseBlock: dom.textHasLicenseBlock, openLicenseMark: dom.textHasOpenLicenseMark, unconfirmedWarn: dom.textHasUnconfirmedWarn, redWarnbox: dom.hasRedWarnbox, hasCheckedNote: dom.textHasChecked, warnboxes: dom.warnboxes }
    });
    log('station ' + meta.order + ' ' + meta.id + ' pass=' + passed + ' img=' + dom.img.naturalWidth + 'x' + dom.img.naturalHeight + ' title=' + dom.title);
  }
  report.checks.stations = { pass: stationResults.length === 20 && stationResults.every(s => s.pass), count: stationResults.length, items: stationResults };
  await page.screenshot({ path: path.join(ART, 'desktop-station-last.png'), type: 'png' });
  // ================= B. visible pin hover + real click picking =================
  const setCamOn = async (targetPage, id, dist, az, el) => targetPage.evaluate(({ id, dist, az, el }) => {
    const D = window.__HENAN_DATA__;
    const s = D.stations.find(x => x.id === id);
    const c = D.geo.geoWeb.center;
    const kmLon = 111.32 * Math.cos(c[1] * Math.PI / 180), kmLat = 111.13;
    const x = (s.lon - c[0]) * kmLon, z = -(s.lat - c[1]) * kmLat;
    window.__henanMap.setCamera({ x, z, dist, az, el });
    return { x, z };
  }, { id, dist, az, el });
  async function probeHover(pageObj, frameObj, targetId, pin, ox, oy) {
    const offs = [[0, -4], [0, -10], [6, -4], [-6, -4], [10, -10], [-10, -10], [0, 4], [14, -2], [-14, -2], [0, -16]];
    for (const [dx, dy] of offs) {
      const x = Math.round(pin.x + dx), y = Math.round(pin.y + dy);
      await pageObj.mouse.move(Math.round(ox + x), Math.round(oy + y));
      await sleep(130);
      const st = await frameObj.evaluate(() => { const s = window.__henanMap.getState(); const tt = document.getElementById('tooltip'); return { hoverId: s.hoverId, tipShown: tt ? tt.classList.contains('show') : false, tip: tt ? (tt.innerText || '').replace(/\s+/g, ' ').trim() : '' }; });
      if (st.hoverId === targetId) return { found: true, dx, dy, x, y, tip: st.tip, tipShown: st.tipShown };
    }
    return { found: false };
  }
  const pickTargets = ['yinxu', 'yuntaishan', 'neixiang', 'taihaoling'];
  const preOthers = ['shaolin-si', 'luoyang-museum', 'gaocheng', 'daxiangguosi'];
  const pickResults = [];
  for (let k = 0; k < pickTargets.length; k++) {
    const target = pickTargets[k], other = preOthers[k];
    await realClickEl(page, '#stationList .st-item[data-id="' + other + '"]');
    let preOk = false;
    try { await page.waitForFunction(id => window.__henanMap.getState().activeId === id, { timeout: 8000, polling: 60 }, other); preOk = true; } catch (e) {}
    let pin = null, camTry = 0;
    const camTries = [[150, -0.36, 0.62], [190, 0.5, 0.7], [120, -0.75, 0.58]];
    for (let a = 0; a < camTries.length; a++) {
      camTry = a + 1;
      await setCamOn(page, target, camTries[a][0], camTries[a][1], camTries[a][2]);
      await waitSettled(page, 30000);
      const pins = await page.evaluate(() => window.__henanMap.pinsScreen());
      const p = pins.find(q => q.id === target) || null;
      pin = p;
      if (p && p.inView && !p.covered && p.x > 340 && p.x < 1440 - 450 && p.y > 70 && p.y < 880) break;
    }
    const before = await getState(page);
    let probe = { found: false }, activeAfter = null, clickPoint = null;
    const attemptsLog = [];
    for (let attempt = 1; attempt <= 3; attempt++) {
      if (!(pin && pin.inView && !pin.covered)) break;
      const rec = { attempt, probeFound: false, clickPoint: null, activeIdAfter: null };
      probe = await probeHover(page, page, target, pin, 0, 0);
      rec.probeFound = probe.found;
      if (probe.found) {
        clickPoint = { x: probe.x, y: probe.y }; rec.clickPoint = clickPoint;
        await page.mouse.move(probe.x, probe.y, { steps: 3 });
        await sleep(90);
        await page.mouse.down();
        await sleep(60);
        await page.mouse.up();
        try { await page.waitForFunction(id => window.__henanMap.getState().activeId === id, { timeout: 10000, polling: 80 }, target); } catch (e) {}
        activeAfter = (await getState(page)).activeId; rec.activeIdAfter = activeAfter;
        attemptsLog.push(rec);
        if (activeAfter === target) break;
      } else { attemptsLog.push(rec); }
      await sleep(350);
    }
    const passed = !!(preOk && before.activeId && before.activeId !== target && pin && pin.inView && !pin.covered && probe.found && activeAfter === target && attemptsLog.length <= 3);
    pickResults.push({
      target, pass: passed, preSelectedOther: other, preOk,
      activeIdBeforeClick: before.activeId, activeIdIsOtherBefore: !!(before.activeId && before.activeId !== target),
      cameraAttempts: camTry, usedCameraOnlyHelper: true,
      pinScreen: pin ? { x: Math.round(pin.x), y: Math.round(pin.y), inView: pin.inView, covered: pin.covered, topEl: pin.topEl } : null,
      hoverProbe: probe, clickPoint, tooltipBeforeClick: probe.found ? probe.tip : null, activeIdAfter: activeAfter,
      attempts: attemptsLog.length, attemptsLog, retryNote: '同一真实针柱最多 3 次真实鼠标悬停+点击；慢速 SwiftShader 渲染下允许有限重试'
    });
    log('pinPick ' + target + ' pass=' + passed + ' before=' + before.activeId + ' after=' + activeAfter + ' probe=' + (probe.found ? (probe.dx + ',' + probe.dy + ' tip=' + probe.tip) : 'not-found'));
  }
  report.checks.pinPick = { pass: pickResults.length >= 3 && pickResults.every(p => p.pass), count: pickResults.length, items: pickResults };

  // ================= C. auto tour (start -> auto advance -> pause freeze) =================
  const tourC = {};
  {
    const s0 = await getState(page);
    tourC.phaseBefore = s0.tourPhase;
    tourC.clickStart = await realClickEl(page, '#btnTour');
    await waitState(page, "s.tourPhase === 'playing' && s.tourIndex === 0 && s.activeId === window.__HENAN_DATA__.stations[0].id", 8000);
    const stStart = await getState(page);
    tourC.startState = { tourPhase: stStart.tourPhase, tourIndex: stStart.tourIndex, activeId: stStart.activeId, tourStepMs: stStart.tourStepMs };
    const tAdvBeg = Date.now();
    await waitState(page, 's.tourIndex >= 1', 20000);
    tourC.autoAdvanceMs = Date.now() - tAdvBeg;
    const stAdv = await getState(page);
    tourC.afterAdvance = { tourPhase: stAdv.tourPhase, tourIndex: stAdv.tourIndex, activeId: stAdv.activeId };
    tourC.clickPause = await realClickEl(page, '#btnTour');
    await waitState(page, "s.tourPhase === 'paused'", 6000);
    const p1 = await getState(page);
    await sleep(2600);
    const p2 = await getState(page);
    tourC.pause = {
      stateAtPause: { tourPhase: p1.tourPhase, tourIndex: p1.tourIndex, tourElapsed: p1.tourElapsed, activeId: p1.activeId },
      stateAfter2600ms: { tourPhase: p2.tourPhase, tourIndex: p2.tourIndex, tourElapsed: p2.tourElapsed, activeId: p2.activeId },
      frozen: p1.tourIndex === p2.tourIndex && p1.activeId === p2.activeId && p1.tourElapsed === p2.tourElapsed && p2.tourPhase === 'paused'
    };
    report.checks.tour = tourC;
  }
  log('tour advanceMs=' + tourC.autoAdvanceMs + ' pauseFrozen=' + tourC.pause.frozen + ' pausedIndex=' + tourC.pause.stateAtPause.tourIndex);
  // ================= D. paused frame freeze: two screenshots, pixel diff =================
  const freeze = {};
  {
    await waitSettled(page, 40000);
    await sleep(1500);
    const park = await neutralCanvasPoint(page);
    freeze.parkedMouse = park;
    if (park.ok) { await page.mouse.move(park.x, park.y); await sleep(250); }
    freeze.beforeShots = await page.evaluate(() => { const s = window.__henanMap.getState(); return { animating: window.__henanMap.isAnimating(), settled: window.__henanMap.cameraSettled(), tourPhase: s.tourPhase, tourIndex: s.tourIndex, frames: s.frames, activeId: s.activeId }; });
    const shotA = Buffer.from(await page.screenshot({ type: 'png' }));
    await sleep(900);
    const shotB = Buffer.from(await page.screenshot({ type: 'png' }));
    const pa = path.join(ART, 'freeze_a.png'), pb = path.join(ART, 'freeze_b.png');
    fs.writeFileSync(pa, shotA); fs.writeFileSync(pb, shotB);
    const A = await sharp(shotA).raw().toBuffer({ resolveWithObject: true });
    const B = await sharp(shotB).raw().toBuffer({ resolveWithObject: true });
    const ch = A.info.channels, pix = A.info.width * A.info.height;
    let exactDiff = 0, obviousDiff = 0, maxDelta = 0, sumAbs = 0;
    if (A.info.width === B.info.width && A.info.height === B.info.height && ch === B.info.channels) {
      for (let i = 0; i < pix; i++) {
        const o = i * ch; let d = 0;
        for (let c = 0; c < 3; c++) { const dd = Math.abs(A.data[o + c] - B.data[o + c]); sumAbs += dd; if (dd > d) d = dd; }
        if (d > 0) exactDiff++;
        if (d > 8) obviousDiff++;
        if (d > maxDelta) maxDelta = d;
      }
    }
    freeze.framesAfterShot = await page.evaluate(() => window.__henanMap.getState().frames);
    Object.assign(freeze, {
      screenshotA: { file: pa, bytes: shotA.length, sha256: sha256(shotA) },
      screenshotB: { file: pb, bytes: shotB.length, sha256: sha256(shotB) },
      decode: { width: A.info.width, height: A.info.height, channels: ch, pixels: pix },
      diff: { exactChangedPixels: exactDiff, obviousChangedPixels: obviousDiff, obviousThreshold: 8, maxChannelDelta: maxDelta, meanAbsDelta: +(sumAbs / (pix * 3)).toFixed(6) },
      byteIdentical: sha256(shotA) === sha256(shotB)
    });
    freeze.pass = !!(freeze.beforeShots.animating === false && obviousDiff === 0 && exactDiff === 0 && freeze.framesAfterShot > freeze.beforeShots.frames);
  }
  report.checks.freeze = freeze;
  report.artifacts.freeze = { a: 'verify/artifacts/freeze_a.png', b: 'verify/artifacts/freeze_b.png' };
  log('freeze pass=' + freeze.pass + ' exact=' + freeze.diff.exactChangedPixels + ' obvious=' + freeze.diff.obviousChangedPixels + ' byteIdentical=' + freeze.byteIdentical);

  // ================= C (cont). resume -> next clicks -> done stays on last =================
  {
    const cResume = await realClickEl(page, '#btnTour');
    await waitState(page, "s.tourPhase === 'playing'", 6000);
    let clicks = 0;
    for (let i = 0; i < 34; i++) {
      const st = await getState(page);
      if (st.tourPhase === 'done') break;
      await realClickEl(page, '#btnNext');
      clicks++;
      await sleep(240);
    }
    try { await waitState(page, "s.tourPhase === 'done'", 8000); } catch (e) {}
    const d1 = await getState(page);
    const tourText1 = await page.evaluate(() => document.getElementById('tourText').innerText);
    const lastId = await page.evaluate(() => window.__HENAN_DATA__.stations[window.__HENAN_DATA__.stations.length - 1].id);
    const doneAt = Date.now();
    await sleep(4600);
    const d2 = await getState(page);
    await sleep(1200);
    const d3 = await getState(page);
    const tourText2 = await page.evaluate(() => document.getElementById('tourText').innerText);
    tourC.resume = { clickResumeOk: cResume.ok, phasePlayingAfterResume: true };
    tourC.nextClicks = clicks;
    tourC.done = { state: { tourPhase: d1.tourPhase, tourIndex: d1.tourIndex, activeId: d1.activeId, tourElapsed: d1.tourElapsed }, lastStationId: lastId, tourText: tourText1, reachedLast: d1.tourIndex === 19 && d1.activeId === lastId };
    tourC.doneStays = {
      waitedMs: Date.now() - doneAt,
      stateLater: { tourPhase: d2.tourPhase, tourIndex: d2.tourIndex, activeId: d2.activeId },
      stateLater2: { tourPhase: d3.tourPhase, tourIndex: d3.tourIndex, activeId: d3.activeId },
      tourTextLater: tourText2,
      stayedDone: d2.tourPhase === 'done' && d2.tourIndex === 19 && d2.activeId === lastId && d3.tourPhase === 'done' && d3.tourIndex === 19 && d3.activeId === lastId && d2.activeId !== 'longmen-shiku'
    };
    report.checks.tour.pass = !!(tourC.clickStart.ok && tourC.startState.tourPhase === 'playing' && tourC.startState.tourIndex === 0 && tourC.afterAdvance.tourIndex >= 1 && tourC.autoAdvanceMs > 1500 && tourC.autoAdvanceMs < 30000 && tourC.pause.frozen && tourC.done.reachedLast && tourC.done.state.tourPhase === 'done' && tourC.doneStays.stayedDone && /不再循环/.test(tourC.done.tourText));
  }
  log('tour pass=' + report.checks.tour.pass + ' nextClicks=' + tourC.nextClicks + ' doneIndex=' + tourC.done.state.tourIndex + ' doneActive=' + tourC.done.state.activeId + ' stayed=' + tourC.doneStays.stayedDone);
  await page.screenshot({ path: path.join(ART, 'desktop-tour-done.png'), type: 'png' });
  // ================= E. sidebar collapse + real pan / wheel zoom / right-drag rotate =================
  const cam = {};
  {
    let st = await getState(page);
    if (st.sidebarOpen !== true) { await realClickEl(page, '#btnSidebar'); await waitState(page, 's.sidebarOpen === true', 4000); await sleep(500); }
    cam.clickCollapse = await realClickEl(page, '#btnCollapse');
    await waitState(page, 's.sidebarOpen === false', 4000);
    const sidebarCls = await page.evaluate(() => document.getElementById('sidebar').className);
    await sleep(600);
    const c0 = await getState(page);
    const pt = await neutralCanvasPoint(page);
    const hitEl = await page.evaluate(({ x, y }) => { const e = document.elementFromPoint(x, y); return e ? (e.id || e.tagName) : null; }, pt);
    await page.mouse.move(pt.x, pt.y, { steps: 3 });
    await sleep(120);
    await page.mouse.down();
    await page.mouse.move(pt.x + 150, pt.y + 80, { steps: 14 });
    await sleep(80);
    await page.mouse.up();
    await waitSettled(page, 30000);
    const c1 = await getState(page);
    await page.mouse.move(pt.x, pt.y, { steps: 2 });
    await sleep(140);
    await page.mouse.wheel({ deltaY: -360 });
    await sleep(160);
    await waitSettled(page, 30000);
    const c2 = await getState(page);
    await page.mouse.move(pt.x, pt.y, { steps: 2 });
    await sleep(120);
    await page.mouse.down({ button: 'right' });
    await page.mouse.move(pt.x - 150, pt.y + 45, { steps: 14 });
    await sleep(80);
    await page.mouse.up({ button: 'right' });
    await waitSettled(page, 30000);
    const c3 = await getState(page);
    const cp = c => ({ x: +c.x.toFixed(3), y: +c.y.toFixed(3), z: +c.z.toFixed(3), dist: +c.dist.toFixed(3), az: +c.az.toFixed(4), el: +c.el.toFixed(4), px: +c.px.toFixed(3), py: +c.py.toFixed(3), pz: +c.pz.toFixed(3), settled: c.settled });
    cam.sidebarCollapsed = { sidebarOpenBefore: c0.sidebarOpen, sidebarClass: sidebarCls };
    cam.point = { x: pt.x, y: pt.y, hitEl };
    cam.pan = { before: cp(c0.camera), after: cp(c1.camera), targetDeltaKm: +Math.hypot(c1.camera.x - c0.camera.x, c1.camera.z - c0.camera.z).toFixed(3), camPosDeltaKm: +Math.hypot(c1.camera.px - c0.camera.px, c1.camera.pz - c0.camera.pz).toFixed(3), activeIdUnchanged: c0.activeId === c1.activeId };
    cam.zoom = { before: { dist: +c1.camera.dist.toFixed(3) }, after: { dist: +c2.camera.dist.toFixed(3) }, deltaKm: +(c2.camera.dist - c1.camera.dist).toFixed(3), factor: +(c2.camera.dist / c1.camera.dist).toFixed(4) };
    cam.rotate = { before: { az: +c2.camera.az.toFixed(4), el: +c2.camera.el.toFixed(4) }, after: { az: +c3.camera.az.toFixed(4), el: +c3.camera.el.toFixed(4) }, deltaAz: +(c3.camera.az - c2.camera.az).toFixed(4), deltaEl: +(c3.camera.el - c2.camera.el).toFixed(4), camPosDeltaKm: +Math.hypot(c3.camera.px - c2.camera.px, c3.camera.py - c2.camera.py, c3.camera.pz - c2.camera.pz).toFixed(3) };
    cam.settledFlags = { c0: c0.camera.settled, c1: c1.camera.settled, c2: c2.camera.settled, c3: c3.camera.settled };
    cam.pass = !!(cam.clickCollapse.ok && cam.sidebarCollapsed.sidebarOpenBefore === false && /collapsed/.test(sidebarCls) && hitEl === 'scene' && cam.pan.targetDeltaKm > 0.5 && cam.pan.camPosDeltaKm > 0.5 && cam.pan.activeIdUnchanged && cam.zoom.factor < 0.95 && Math.abs(cam.zoom.deltaKm) > 2 && Math.abs(cam.rotate.deltaAz) > 0.05 && Math.abs(cam.rotate.deltaEl) > 0.01 && cam.rotate.camPosDeltaKm > 0.5 && c1.camera.settled && c2.camera.settled && c3.camera.settled);
  }
  report.checks.cameraControls = cam;
  log('camera pass=' + cam.pass + ' panKm=' + cam.pan.targetDeltaKm + ' zoomFactor=' + cam.zoom.factor + ' dAz=' + cam.rotate.deltaAz + ' dEl=' + cam.rotate.deltaEl);
  await page.screenshot({ path: path.join(ART, 'desktop-sidebar-collapsed.png'), type: 'png' });
  // ================= F. iframe embed (verify/iframe-test.html -> ../dist/henan-3d-travel-map.html) =================
  const mainPerf = await page.evaluate(() => ({ httpEntries: performance.getEntriesByType("resource").map(e => e.name).filter(n => /^https?:/i.test(n)), extAttr: document.querySelectorAll("[src^=\"http\"],[src^=\"//\"],[href^=\"http\"],[href^=\"//\"]").length, scriptsWithSrc: document.querySelectorAll("script[src]").length, linksWithHref: document.querySelectorAll("link[href]").length }));
  await page.close();
  log("main page captured and closed before iframe test");
  const ifr = {};
  const ipage = await browser.newPage();
  Object.assign(bucketIframe, watch(ipage, 'iframe'));
  ipage.setDefaultTimeout(90000);
  try {
    await ipage.setViewport({ width: 1360, height: 860, deviceScaleFactor: 1 });
    const iframeTestUrl = pathToFileURL(path.join(VERIFY, 'iframe-test.html')).href;
    // CDP Page.navigate returns once navigation is committed; Puppeteer goto() would wait for the heavy child iframe DOMContentLoaded too
    const icdp = await ipage.createCDPSession();
    await icdp.send('Page.enable');
    const navRes = await icdp.send('Page.navigate', { url: iframeTestUrl });
    if (navRes.errorText) throw new Error('iframe parent navigation failed: ' + navRes.errorText);
    await sleep(400);
    let frame = null;
    for (let i = 0; i < 80 && !frame; i++) { frame = ipage.frames().find(f => f.url().includes('henan-3d-travel-map.html')); if (!frame) await sleep(250); }
    if (!frame) throw new Error('iframe frame not found');
    await frame.waitForFunction(READY_FN, { timeout: 300000, polling: 400 });
    try { await frame.waitForFunction(() => !document.getElementById('loading'), { timeout: 25000, polling: 250 }); } catch (e) {}
    await frame.waitForFunction(() => window.__henanMap.cameraSettled(), { timeout: 40000, polling: 150 });
    const rect = await ipage.evaluate(() => { const f = document.getElementById('f'); const r = f.getBoundingClientRect(); return { left: r.left, top: r.top, width: r.width, height: r.height }; });
    const inner = await frame.evaluate(() => ({ w: window.innerWidth, h: window.innerHeight, sidebarOpen: window.__henanMap.getState().sidebarOpen }));
    ifr.parent = { url: iframeTestUrl, iframeRect: rect, frameViewport: inner };
    const lr = await frame.evaluate(() => {
      const el = document.querySelector('#stationList .st-item[data-id="shaolin-si"]');
      el.scrollIntoView({ block: 'center', behavior: 'instant' });
      const r = el.getBoundingClientRect();
      const x = r.left + r.width / 2, y = r.top + r.height / 2;
      const hit = document.elementFromPoint(x, y);
      return { x: Math.round(x), y: Math.round(y), hitOk: !!(hit && (hit === el || el.contains(hit))) };
    });
    await ipage.mouse.move(rect.left + lr.x, rect.top + lr.y, { steps: 3 });
    await sleep(70);
    await ipage.mouse.down(); await sleep(40); await ipage.mouse.up();
    try { await frame.waitForFunction(() => window.__henanMap.getState().activeId === 'shaolin-si', { timeout: 8000, polling: 80 }); } catch (e) {}
    const listAfter = await frame.evaluate(() => window.__henanMap.getState().activeId);
    const pinTarget = 'yinxu';
    let pinHit = null, pinProbe = { found: false }, pinActiveAfter = null;
    await frame.evaluate(({ id }) => {
      const D = window.__HENAN_DATA__; const s = D.stations.find(x => x.id === id); const c = D.geo.geoWeb.center;
      const kmLon = 111.32 * Math.cos(c[1] * Math.PI / 180), kmLat = 111.13;
      window.__henanMap.setCamera({ x: (s.lon - c[0]) * kmLon, z: -(s.lat - c[1]) * kmLat, dist: 150, az: -0.36, el: 0.62 });
    }, { id: pinTarget });
    await frame.waitForFunction(() => window.__henanMap.cameraSettled(), { timeout: 30000, polling: 150 });
    const pinsInFrame = await frame.evaluate(() => window.__henanMap.pinsScreen());
    const fpin = pinsInFrame.find(p => p.id === pinTarget);
    const pinAttemptsLog = [];
    if (fpin && fpin.inView && !fpin.covered) {
      pinHit = { x: Math.round(fpin.x), y: Math.round(fpin.y), inView: fpin.inView, covered: fpin.covered };
      for (let attempt = 1; attempt <= 3; attempt++) {
        const rec = { attempt, probeFound: false, activeIdAfter: null };
        pinProbe = await probeHover(ipage, frame, pinTarget, fpin, rect.left, rect.top);
        rec.probeFound = pinProbe.found;
        if (pinProbe.found) {
          await ipage.mouse.move(rect.left + pinProbe.x, rect.top + pinProbe.y, { steps: 3 });
          await sleep(90);
          await ipage.mouse.down(); await sleep(60); await ipage.mouse.up();
          try { await frame.waitForFunction(id => window.__henanMap.getState().activeId === id, { timeout: 10000, polling: 80 }, pinTarget); } catch (e) {}
          pinActiveAfter = await frame.evaluate(() => window.__henanMap.getState().activeId);
          rec.activeIdAfter = pinActiveAfter;
          pinAttemptsLog.push(rec);
          if (pinActiveAfter === pinTarget) break;
        } else { pinAttemptsLog.push(rec); }
        await sleep(350);
      }
    }
    await frame.waitForFunction(() => window.__henanMap.cameraSettled(), { timeout: 30000, polling: 150 });
    const fpt = await frame.evaluate(() => {
      const W = window.innerWidth, H = window.innerHeight; const c = document.getElementById('scene'); const pins = window.__henanMap.pinsScreen();
      const cands = [[0.46, 0.82], [0.40, 0.74], [0.52, 0.7], [0.44, 0.6], [0.36, 0.52]];
      for (const [fx, fy] of cands) {
        const x = Math.round(W * fx), y = Math.round(H * fy);
        if (document.elementFromPoint(x, y) !== c) continue;
        let near = false; for (const p of pins) if (p.inView && Math.hypot(p.x - x, p.y - y) < 80) near = true;
        if (!near) return { ok: true, x, y };
      }
      return { ok: false };
    });
    let pdrag = null;
    if (fpt.ok) {
      const cf0 = await frame.evaluate(() => window.__henanMap.getState().camera);
      await ipage.mouse.move(rect.left + fpt.x, rect.top + fpt.y, { steps: 3 });
      await sleep(100);
      await ipage.mouse.down();
      await ipage.mouse.move(rect.left + fpt.x + 120, rect.top + fpt.y + 60, { steps: 12 });
      await sleep(70);
      await ipage.mouse.up();
      await frame.waitForFunction(() => window.__henanMap.cameraSettled(), { timeout: 30000, polling: 150 });
      const cf1 = await frame.evaluate(() => window.__henanMap.getState().camera);
      pdrag = { before: { x: +cf0.x.toFixed(3), z: +cf0.z.toFixed(3) }, after: { x: +cf1.x.toFixed(3), z: +cf1.z.toFixed(3) }, targetDeltaKm: +Math.hypot(cf1.x - cf0.x, cf1.z - cf0.z).toFixed(3) };
    }
    const resEntries = await frame.evaluate(() => performance.getEntriesByType('resource').map(e => e.name).filter(n => /^https?:/i.test(n)));
    const domRes = await frame.evaluate(() => ({ extSrcAttr: document.querySelectorAll('[src^="http"],[src^="//"],[href^="http"]').length }));
    ifr.checks = {
      listClick: { x: lr.x, y: lr.y, hitOk: lr.hitOk, activeIdAfter: listAfter, pass: lr.hitOk && listAfter === 'shaolin-si' },
      pinPick: { pinScreen: pinHit, hoverProbe: pinProbe, activeIdBefore: 'shaolin-si', activeIdAfter: pinActiveAfter, attempts: pinAttemptsLog.length, attemptsLog: pinAttemptsLog, pass: !!(pinHit && pinProbe.found && pinActiveAfter === pinTarget && pinActiveAfter !== 'shaolin-si' && pinAttemptsLog.length <= 3) },
      panDrag: pdrag, iframeResourceEntriesExternal: resEntries, domExtAttrCount: domRes.extSrcAttr
    };
    ifr.artifacts = { screenshot: path.join(ART, 'iframe-test.png') };
    await ipage.screenshot({ path: path.join(ART, 'iframe-test.png'), type: 'png' });
    ifr.pass = !!(ifr.checks.listClick.pass && ifr.checks.pinPick.pass && pdrag && pdrag.targetDeltaKm > 0.5 && resEntries.length === 0 && domRes.extSrcAttr === 0);
  } catch (e) {
    ifr.pass = false; ifr.error = String((e && e.stack) || e).slice(0, 800);
  } finally {
    try { await ipage.close(); } catch (e) {}
  }
  report.checks.iframe = ifr;
  log('iframe pass=' + ifr.pass + (ifr.error ? ' error=' + ifr.error : ''));
  // ================= G. 390px mobile touch =================
  const mob = {};
  const mpage = await browser.newPage();
  Object.assign(bucketMobile, watch(mpage, 'mobile'));
  mpage.setDefaultTimeout(90000);
  try {
    await mpage.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
    await mpage.goto(HTML_URL, { waitUntil: 'load', timeout: 120000 });
    await ready(mpage);
    const m0 = await mpage.evaluate(() => ({ scrollWidth: document.documentElement.scrollWidth, bodyScrollWidth: document.body.scrollWidth, innerWidth: window.innerWidth, clientWidth: document.documentElement.clientWidth, sidebarOpen: window.__henanMap.getState().sidebarOpen, viewport: window.__henanMap.getState().viewport }));
    mob.initial = m0;
    const br = await mpage.evaluate(() => { const r = document.getElementById('btnSidebar').getBoundingClientRect(); return { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2), w: r.width, h: r.height }; });
    await mpage.touchscreen.tap(br.x, br.y);
    await waitState(mpage, 's.sidebarOpen === true', 5000);
    await sleep(550);
    const tapId = 'yinxu';
    const ir = await mpage.evaluate(id => { const el = document.querySelector('#stationList .st-item[data-id="' + id + '"]'); el.scrollIntoView({ block: 'center', behavior: 'instant' }); const r = el.getBoundingClientRect(); return { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) }; }, tapId);
    await mpage.touchscreen.tap(ir.x, ir.y);
    let tapActiveOk = false;
    try { await mpage.waitForFunction(id => window.__henanMap.getState().activeId === id, { timeout: 8000, polling: 80 }, tapId); tapActiveOk = true; } catch (e) {}
    try { await mpage.waitForFunction(() => { const im = document.querySelector('#detail .d-photo img'); return !!(im && im.complete && im.naturalWidth >= 400); }, { timeout: 15000, polling: 100 }); } catch (e) {}
    const mdom = await mpage.evaluate(DOM_INFO);
    await sleep(700);
    const m1 = await mpage.evaluate(() => ({ scrollWidth: document.documentElement.scrollWidth, bodyScrollWidth: document.body.scrollWidth, sidebarOpen: window.__henanMap.getState().sidebarOpen, detailOpen: window.__henanMap.getState().detailOpen, activeId: window.__henanMap.getState().activeId }));
    const mpinTarget = 'longmen-shiku';
    await mpage.evaluate(({ id }) => { const D = window.__HENAN_DATA__; const s = D.stations.find(x => x.id === id); const c = D.geo.geoWeb.center; const kmLon = 111.32 * Math.cos(c[1] * Math.PI / 180), kmLat = 111.13; window.__henanMap.setCamera({ x: (s.lon - c[0]) * kmLon, z: -(s.lat - c[1]) * kmLat, dist: 150, az: -0.36, el: 0.62 }); }, { id: mpinTarget });
    await mpage.waitForFunction(() => window.__henanMap.cameraSettled(), { timeout: 30000, polling: 150 });
    await sleep(350);
    const mpins = await mpage.evaluate(() => window.__henanMap.pinsScreen());
    const mpin = mpins.find(p => p.id === mpinTarget);
    const pinTap = { pinScreen: mpin ? { x: Math.round(mpin.x), y: Math.round(mpin.y), inView: mpin.inView, covered: mpin.covered, topEl: mpin.topEl } : null, attempted: false, activeIdAfter: null };
    if (mpin && mpin.inView && !mpin.covered) {
      pinTap.attempted = true;
      await mpage.touchscreen.tap(Math.round(mpin.x), Math.round(mpin.y));
      try { await mpage.waitForFunction(id => window.__henanMap.getState().activeId === id, { timeout: 8000, polling: 80 }, mpinTarget); } catch (e) {}
      pinTap.activeIdAfter = await mpage.evaluate(() => window.__henanMap.getState().activeId);
    }
    await sleep(400);
    const m2 = await mpage.evaluate(() => ({ scrollWidth: document.documentElement.scrollWidth, bodyScrollWidth: document.body.scrollWidth, innerWidth: window.innerWidth, activeId: window.__henanMap.getState().activeId }));
    await mpage.screenshot({ path: path.join(ART, 'mobile-390.png'), type: 'png' });
    mob.sidebarButtonTap = br;
    mob.stationTap = { id: tapId, at: ir.x + ',' + ir.y, activeOk: tapActiveOk };
    mob.dom = { title: mdom.title, highlights: mdom.highlights, tips: mdom.tips, imgNaturalWidth: mdom.img.naturalWidth, imgNaturalHeight: mdom.img.naturalHeight, decodeOk: mdom.img.decodeOk, hasDisclaimer: mdom.textHasDisclaimer, hasLicenseBlock: mdom.textHasLicenseBlock };
    mob.afterStationTap = m1;
    mob.pinTap = pinTap;
    mob.final = m2;
    mob.pass = !!(m0.innerWidth === 390 && m0.scrollWidth <= 390 && m0.bodyScrollWidth <= 390 && m0.sidebarOpen === false && tapActiveOk && mdom.title === '殷墟' && mdom.img.decodeOk && m1.scrollWidth <= 390 && m1.bodyScrollWidth <= 390 && m1.detailOpen === true && m1.sidebarOpen === false && m2.scrollWidth <= 390 && m2.bodyScrollWidth <= 390);
  } catch (e) {
    mob.pass = false; mob.error = String((e && e.stack) || e).slice(0, 800);
  } finally {
    try { await mpage.close(); } catch (e) {}
  }
  report.checks.mobile390 = mob;
  log('mobile pass=' + mob.pass + (mob.error ? ' error=' + mob.error : ''));
  // ================= H. JS errors + external requests =================
  const allBuckets = [bucketMain, bucketIframe, bucketMobile];
  const ext = allBuckets.flatMap(b => b.externalRequests.map(x => ({ page: b.name, ...x })));
  const perr = allBuckets.flatMap(b => b.pageErrors.map(x => ({ page: b.name, error: x })));
  const cerr = allBuckets.flatMap(b => b.consoleErrors.map(x => ({ page: b.name, error: x })));
  const rf = allBuckets.flatMap(b => b.requestFailed.map(x => ({ page: b.name, ...x })));
  const reqSummary = allBuckets.map(b => ({ page: b.name, total: b.requests.length, external: b.externalRequests.length, failed: b.requestFailed.length, consoleErrors: b.consoleErrors.length, pageErrors: b.pageErrors.length, sample: b.requests.slice(0, 6) }));
  report.checks.errorsAndRequests = {
    pass: ext.length === 0 && perr.length === 0 && cerr.length === 0 && rf.length === 0 && mainPerf.httpEntries.length === 0 && mainPerf.extAttr === 0 && mainPerf.scriptsWithSrc === 0 && mainPerf.linksWithHref === 0,
    externalRequests: ext, pageErrors: perr, consoleErrors: cerr, requestFailed: rf, perPage: reqSummary, mainPagePerf: mainPerf,
    consoleWarnings: allBuckets.flatMap(b => b.consoleWarnings.map(x => ({ page: b.name, warning: x }))).slice(0, 20)
  };
  log('errorsAndRequests pass=' + report.checks.errorsAndRequests.pass + ' ext=' + ext.length + ' pageErr=' + perr.length + ' consoleErr=' + cerr.length + ' failed=' + rf.length);
  try { if (!page.isClosed()) await page.close(); } catch (e) {}
} catch (fatal) {
  report.fatalError = String((fatal && fatal.stack) || fatal).slice(0, 2000);
  log('FATAL ' + report.fatalError);
} finally {
  try { await browser.close(); } catch (e) {}
}

// ================= SHA binding (start vs end) + overall verdict =================
const htmlBufEnd = fs.readFileSync(DIST_HTML);
report.htmlSha256End = sha256(htmlBufEnd);
report.shaMatched = report.htmlSha256End === report.htmlSha256Start;
report.htmlBytesEnd = htmlBufEnd.length;
const checkNames = Object.keys(report.checks);
const failed = checkNames.filter(k => !report.checks[k].pass);
report.overall = {
  pass: !report.fatalError && report.shaMatched === true && failed.length === 0 && checkNames.length >= 8,
  failedChecks: failed, checksRun: checkNames, htmlSha256: report.htmlSha256Start, htmlBytes: report.htmlBytesStart || report.htmlBytes, finishedAt: nowIso()
};
// ================= report files =================
const ts = new Date().toISOString().replace(/[:.]/g, '-');
const reportPath = path.join(VERIFY, 'report.json');
if (fs.existsSync(reportPath)) {
  try {
    const prev = fs.readFileSync(reportPath);
    let prevPass = null;
    try { prevPass = JSON.parse(prev.toString('utf8')).overall.pass; } catch (e) {}
    fs.writeFileSync(path.join(HIST, 'report-' + ts + (prevPass === false ? '-failed' : '-previous') + '.json'), prev);
  } catch (e) {}
}
fs.writeFileSync(reportPath, JSON.stringify(report, null, 1), 'utf8');
if (!report.overall.pass) fs.writeFileSync(path.join(HIST, 'report-failed-' + ts + '.json'), JSON.stringify(report, null, 1), 'utf8');
const C = report.checks;
const summary = {
  generatedAt: report.generatedAt, finishedAt: report.overall.finishedAt,
  html: { path: report.htmlPath, bytes: report.htmlBytes, sha256: report.htmlSha256Start, sha256End: report.htmlSha256End, shaMatched: report.shaMatched },
  chrome: report.chrome.version, node: report.node, harness: 'puppeteer-core headless + SwiftShader; real mouse/wheel/touch input',
  pass: report.overall.pass, failedChecks: failed,
  checks: {
    load: C.load ? { pass: C.load.pass, ms: C.load.loadMs, data: C.load.dataCheck } : null,
    stations20: C.stations ? { pass: C.stations.pass, count: C.stations.count, passed: C.stations.items.filter(x => x.pass).length } : null,
    pinPick: C.pinPick ? { pass: C.pinPick.pass, items: C.pinPick.items.map(x => ({ target: x.target, pass: x.pass, before: x.activeIdBeforeClick, after: x.activeIdAfter, tip: x.tooltipBeforeClick, attempts: x.attempts })) } : null,
    tour: C.tour ? { pass: C.tour.pass, autoAdvanceMs: C.tour.autoAdvanceMs, pauseFrozen: C.tour.pause && C.tour.pause.frozen, nextClicks: C.tour.nextClicks, doneIndex: C.tour.done && C.tour.done.state.tourIndex, doneActiveId: C.tour.done && C.tour.done.state.activeId, stayedDone: C.tour.doneStays && C.tour.doneStays.stayedDone } : null,
    freeze: C.freeze ? { pass: C.freeze.pass, diff: C.freeze.diff, byteIdentical: C.freeze.byteIdentical, decode: C.freeze.decode } : null,
    cameraControls: C.cameraControls ? { pass: C.cameraControls.pass, panKm: C.cameraControls.pan.targetDeltaKm, zoomFactor: C.cameraControls.zoom.factor, rotate: { dAz: C.cameraControls.rotate.deltaAz, dEl: C.cameraControls.rotate.deltaEl } } : null,
    iframe: C.iframe ? { pass: C.iframe.pass, listClick: C.iframe.checks && C.iframe.checks.listClick.pass, pinPick: C.iframe.checks && C.iframe.checks.pinPick.pass, panKm: C.iframe.checks && C.iframe.checks.panDrag && C.iframe.checks.panDrag.targetDeltaKm } : null,
    mobile390: C.mobile390 ? { pass: C.mobile390.pass, initialScrollWidth: C.mobile390.initial && C.mobile390.initial.scrollWidth, stationTap: C.mobile390.stationTap, pinTap: C.mobile390.pinTap && { attempted: C.mobile390.pinTap.attempted, after: C.mobile390.pinTap.activeIdAfter }, finalScrollWidth: C.mobile390.final && C.mobile390.final.scrollWidth } : null,
    errorsAndRequests: C.errorsAndRequests ? { pass: C.errorsAndRequests.pass, externalRequests: C.errorsAndRequests.externalRequests.length, pageErrors: C.errorsAndRequests.pageErrors.length, consoleErrors: C.errorsAndRequests.consoleErrors.length, requestFailed: C.errorsAndRequests.requestFailed.length } : null
  }
};
fs.writeFileSync(path.join(VERIFY, 'verification-summary.json'), JSON.stringify(summary, null, 1), 'utf8');
log('OVERALL pass=' + report.overall.pass + ' failed=' + JSON.stringify(failed) + ' shaMatched=' + report.shaMatched);
process.exit(report.overall.pass ? 0 : 1);








