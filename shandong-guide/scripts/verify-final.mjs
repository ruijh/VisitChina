import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const FILE = path.join(ROOT, 'dist/shandong-3d-travel-map.html');
const OUT = path.join(ROOT, 'verify');
const shaOf = () => crypto.createHash('sha256').update(fs.readFileSync(FILE)).digest('hex');
const sha0 = shaOf();
const bytes0 = fs.statSync(FILE).size;
const EXE = process.env.BROWSER || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const stops = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/stations-20.json'), 'utf8'));
const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'build/build-manifest.json'), 'utf8'));
const ARGS = process.argv.slice(2);
const RUN_ALL = ARGS.length === 0;
const WANT = (name) => RUN_ALL || ARGS.includes(name);

// 与 scripts/build-data.mjs 完全一致的源作者归一化：strip HTML -> decode entities -> collapse whitespace -> 去推定前缀
const decodeEntities = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|[a-z][a-z0-9]+);/gi, (m, e) => {
  const k = e.toLowerCase();
  if (k[0] === '#') { const n = k[1] === 'x' ? parseInt(k.slice(2), 16) : parseInt(k.slice(1), 10); return Number.isFinite(n) ? String.fromCodePoint(n) : m; }
  return ({ amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' })[k] ?? m;
});
const plainText = (s) => decodeEntities(String(s ?? '').replace(/<[^>]*>/g, '')).replace(/\s+/g, ' ').trim();
const plainAuthor = (s) => plainText(s).replace(/No machine-readable author provided\.\s*/i, '').trim();

const report = {
  schemaVersion: 2,
  when: new Date().toISOString(),
  html: { path: 'dist/shandong-3d-travel-map.html', bytes: bytes0, sha256: sha0 },
  manifest: { path: 'build/build-manifest.json', sha256: manifest.sha256, bytes: manifest.bytes },
  browser: { executable: EXE, input: 'real Playwright pointer/mouse/CDP touch/click events; no station picker invoked through internal select; tour driven by real #btn-play clicks' },
  mode: RUN_ALL ? 'all' : ARGS.join('+'),
  checks: [], stationChecks: [], errors: [], externalHttp: [],
};
let mode = 'init';
const check = (id, passed, evidence) => {
  report.checks.push({ id, passed: Boolean(passed), mode, evidence });
  console.log((passed ? 'PASS ' : 'FAIL ') + '[' + mode + '] ' + id + ' ' + JSON.stringify(evidence).slice(0, 420));
};
const modeErrors = () => report.errors.filter((e) => e.mode === mode);
const modeHttp = () => report.externalHttp.filter((e) => e.mode === mode);
const closeMode = () => {
  check('zero-js-errors', modeErrors().length === 0, modeErrors());
  check('zero-external-http', modeHttp().length === 0, modeHttp());
};

const browser = await chromium.launch({ executablePath: EXE, headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
function observe(p) {
  p.on('pageerror', (e) => report.errors.push({ mode, type: 'pageerror', text: e.message }));
  p.on('console', (m) => { if (m.type() === 'error') report.errors.push({ mode, type: 'console-error', text: m.text() }); });
  p.on('request', (r) => { if (/^https?:\/\//i.test(r.url())) report.externalHttp.push({ mode, url: r.url(), type: r.resourceType() }); });
  p.on('requestfailed', (r) => report.errors.push({ mode, type: 'requestfailed', text: r.url() + ' ' + (r.failure() ? r.failure().errorText : '') }));
}
async function open(query = '', options = {}) {
  const context = await browser.newContext({ viewport: options.viewport || { width: 1440, height: 900 }, deviceScaleFactor: 1, hasTouch: !!options.touch, isMobile: !!options.touch });
  const page = await context.newPage();
  observe(page);
  await page.goto(pathToFileURL(FILE).href + query);
  await page.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 120000 });
  await page.waitForTimeout(600);
  return { context, page };
}
async function waitFrames(page, n = 12) {
  await page.evaluate((n) => new Promise((res) => { let i = 0; function go() { if (++i >= n) res(); else requestAnimationFrame(go); } requestAnimationFrame(go); }), n);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function inputSelected(page) {
  return await page.evaluate(() => {
    const d = document.querySelector('#tab-detail .detail');
    const img = d ? d.querySelector('.d-photo img') : null;
    const dn = d ? d.querySelector('.d-name') : null;
    const name = dn ? Array.prototype.filter.call(dn.childNodes, (n) => n.nodeType === 3).map((n) => n.textContent).join('').trim() : null;
    const licA = d ? d.querySelector('.photo-license a') : null;
    const warn = d ? d.querySelector('#licence-warning') : null;
    return {
      id: d ? d.dataset.id : null, name,
      title: d && d.querySelector('.photo-title') ? d.querySelector('.photo-title').textContent : null,
      loaded: !!(img && img.complete && img.naturalWidth === 960 && img.naturalHeight === 640 && img.src.startsWith('data:image/jpeg;base64,')),
      naturalWidth: img ? img.naturalWidth : 0, naturalHeight: img ? img.naturalHeight : 0,
      srcPrefix: img ? img.src.slice(0, 23) : null, imgAlt: img ? img.alt : null,
      credit: d && d.querySelector('.photo-credit') ? d.querySelector('.photo-credit').dataset.photoId : null,
      author: d && d.querySelector('.photo-author') ? d.querySelector('.photo-author').textContent : null,
      source: d && d.querySelector('.photo-source') ? d.querySelector('.photo-source').href : null,
      licence: d && d.querySelector('.photo-license') ? d.querySelector('.photo-license').textContent : null,
      licenseHref: licA ? licA.href : null,
      warningVisible: !!(warn && warn.getBoundingClientRect().height), warningText: warn ? warn.textContent : '',
      fields: d ? [...d.querySelectorAll('.fact')].map((f) => ({ key: f.dataset.field, label: f.querySelector('b') ? f.querySelector('b').textContent : null, value: f.querySelector('span') ? f.querySelector('span').textContent : null, text: f.textContent })) : [],
      highlights: d ? d.querySelectorAll('.hl li').length : 0, tips: d ? d.querySelectorAll('.tips li').length : 0,
    };
  });
}

async function snap(page) {
  return await page.evaluate(() => {
    const g = window.__guide; const s = g.state(); const c = g.camera();
    const d = document.querySelector('#tab-detail .detail');
    const dn = d ? d.querySelector('.d-name') : null;
    const detailName = dn ? Array.prototype.filter.call(dn.childNodes, (n) => n.nodeType === 3).map((n) => n.textContent).join('').trim() : null;
    const toast = document.getElementById('toast');
    return {
      index: s.index, playing: s.playing, phase: s.phase, progress: Math.round(s.progress * 1000) / 1000, frames: s.frames, avgDt: Math.round(s.avgDt * 1000) / 1000,
      detail: d ? d.dataset.id : null, detailName,
      counter: document.getElementById('counter') ? document.getElementById('counter').textContent : null,
      stopName: document.getElementById('stop-name') ? document.getElementById('stop-name').textContent : null,
      btnText: document.getElementById('btn-play') ? document.getElementById('btn-play').textContent : null,
      btnState: document.getElementById('btn-play') ? document.getElementById('btn-play').dataset.state : null,
      progStyle: document.getElementById('prog') ? document.getElementById('prog').style.width : null,
      camera: { tx: c.tx, ty: c.ty, tz: c.tz, theta: c.theta, phi: c.phi, dist: c.dist, animating: c.animating },
      toast: toast ? toast.textContent : null, toastOn: toast ? toast.classList.contains('is-on') : false,
    };
  });
}

try {
  if (WANT('static')) {
    mode = 'static';
    const { context, page } = await open('?q=low');
    const count = await page.locator('.item').count();
    check('station-count', count === 20, { count, expected: stops.length });
    const FIELD_LABELS = { bestSeason: '最佳季节', duration: '建议时长', hours: '开放时间', ticket: '票价（动态）', booking: '预约须知', transport: '交通' };
    for (let i = 0; i < stops.length; i++) {
      const s = stops[i];
      await page.click('[data-tab="list"]');
      const item = page.locator('.item').filter({ hasText: s.name }).first();
      await item.scrollIntoViewIfNeeded();
      await item.click();
      await page.waitForFunction((id) => document.querySelector('#tab-detail .detail') && document.querySelector('#tab-detail .detail').dataset.id === id, s.id, { timeout: 15000 });
      await waitFrames(page, 2);
      const got = await inputSelected(page);
      const expectedAuthor = '摄影作者：' + plainAuthor(s.photoMeta.artist);
      const expectedLicenseUrl = s.photoMeta.licenseUrl.replace(/^http:/, 'https:');
      const fieldChecks = {};
      for (const k of Object.keys(FIELD_LABELS)) {
        const f = got.fields.find((x) => x.key === k);
        const expectedText = FIELD_LABELS[k] + String(s[k] ?? '');
        fieldChecks[k] = { expected: expectedText, actual: f ? f.text : null, ok: !!(f && f.text === expectedText && f.value === String(s[k] ?? s[k])) };
      }
      const cond = {
        id: got.id === s.id,
        name: got.name === s.name,
        title: got.title === s.photoMeta.title,
        photoDecoded: !!(got.loaded && got.srcPrefix === 'data:image/jpeg;base64,' && got.imgAlt === s.name + ' 实拍照片'),
        author: got.author === expectedAuthor && !/[<>]/.test(got.author) && !/&[a-z#0-9]+;/i.test(got.author),
        source: got.source === s.photoMeta.pageUrl,
        licence: !!(got.licence && got.licence.includes(s.photoMeta.license) && got.licenseHref === expectedLicenseUrl),
        warning: !!(got.warningVisible && got.warningText.length > 10),
        credit: got.credit === s.id,
        highlights: got.highlights >= 5,
        tips: got.tips >= 3,
        sixFields: Object.keys(FIELD_LABELS).every((k) => fieldChecks[k].ok),
      };
      const ok = Object.keys(cond).every((k) => cond[k]);
      report.stationChecks.push({ index: i + 1, id: s.id, name: s.name, ok, conditions: cond, expected: { author: expectedAuthor, title: s.photoMeta.title, source: s.photoMeta.pageUrl, license: s.photoMeta.license, licenseUrl: expectedLicenseUrl }, fields: fieldChecks, evidence: got });
      if (!ok) console.log('STATION FAIL ' + s.id + ' ' + JSON.stringify({ cond, gotAuthor: got.author, expectedAuthor, fields: fieldChecks }).slice(0, 1800));
      await page.screenshot({ path: path.join(OUT, String(i + 1).padStart(2, '0') + '-' + s.id + '.png') });
    }
    const failed = report.stationChecks.filter((x) => !x.ok);
    check('20-list-click-title-photo-author-source-licence', failed.length === 0 && report.stationChecks.length === 20, { passedStations: 20 - failed.length, total: report.stationChecks.length, failed: failed.map((x) => ({ id: x.id, conditions: x.conditions, fields: x.fields })) });
    await page.close(); await context.close(); closeMode();
  }

  if (WANT('controls')) {
    mode = 'controls';
    const { context, page } = await open('?q=low');
    await page.click('#btn-collapse');
    await page.waitForTimeout(1800);
    const clip = await page.locator('#stage').boundingBox();
    const x = clip.x + clip.width * 0.75, y = clip.y + clip.height * 0.75;
    const before = await page.evaluate(() => window.__guide.camera());
    await page.mouse.move(x, y); await page.mouse.down();
    for (let i = 1; i <= 14; i++) await page.mouse.move(x - i * 5, y + i * 2);
    await page.mouse.up();
    await waitFrames(page, 6);
    const pan = await page.evaluate(() => window.__guide.camera());
    check('collapsed-pan', Math.hypot(pan.tx - before.tx, pan.tz - before.tz) > 1, { panDelta: Math.hypot(pan.tx - before.tx, pan.tz - before.tz), from: { tx: before.tx, tz: before.tz }, to: { tx: pan.tx, tz: pan.tz } });
    await page.mouse.wheel(0, -450);
    await waitFrames(page, 6);
    const zoom = await page.evaluate(() => window.__guide.camera());
    check('collapsed-wheel', zoom.dist < pan.dist - 1, { before: pan.dist, after: zoom.dist });
    await page.mouse.move(x, y, { button: 'right' }); await page.mouse.down({ button: 'right' });
    for (let i = 1; i <= 12; i++) await page.mouse.move(x + i * 7, y + i * 2, { button: 'right' });
    await page.mouse.up({ button: 'right' });
    await waitFrames(page, 6);
    const rot = await page.evaluate(() => window.__guide.camera());
    check('collapsed-right-rotate', Math.abs(rot.theta - zoom.theta) > 0.05, { thetaBefore: zoom.theta, thetaAfter: rot.theta });
    await page.click('#btn-expand');
    await page.waitForTimeout(1800);
    await page.evaluate(() => window.__guide.overview());
    await page.waitForFunction(() => !window.__guide.camera().animating, null, { timeout: 120000 });
    await waitFrames(page, 2);
    const pin = await page.evaluate(() => { const q = window.__guide.pin('qufu'); const r = document.getElementById('stage').getBoundingClientRect(); return { x: r.left + q.headScreen.x, y: r.top + q.headScreen.y, inView: q.inView }; });
    await page.mouse.move(pin.x, pin.y);
    await page.mouse.down(); await page.mouse.up();
    await page.waitForFunction(() => document.querySelector('#tab-detail .detail') && document.querySelector('#tab-detail .detail').dataset.id === 'qufu', null, { timeout: 15000 });
    const picked = await page.locator('#tab-detail .detail').getAttribute('data-id');
    check('visible-webgl-pin-real-click', picked === 'qufu' && pin.inView, { physical: { x: pin.x, y: pin.y }, pointer: pin, detail: picked, id: 'qufu' });
    report.pinPickEvidence = { pointer: pin, selected: picked };
    await page.close(); await context.close(); closeMode();
  }

  if (WANT('embed')) {
    mode = 'embed';
    const host = path.join(OUT, 'embed-host.html');
    fs.writeFileSync(host, '<!DOCTYPE html><meta charset="utf-8"><body style="margin:0;background:#111"><iframe id="child" style="width:720px;height:520px;border:0" src="' + pathToFileURL(FILE).href + '?q=low&sidebar=0"></iframe>');
    const context = await browser.newContext({ viewport: { width: 1200, height: 800 }, deviceScaleFactor: 1 });
    const page = await context.newPage();
    observe(page);
    await page.goto(pathToFileURL(host).href, { timeout: 120000 });
    const frame = page.frames().find((f) => f !== page.mainFrame());
    await frame.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 120000 });
    await page.waitForTimeout(1000);
    const frameCount = page.frames().length;
    await frame.click('#btn-expand');
    await frame.click('[data-tab="list"]');
    const item = frame.locator('.item').filter({ hasText: '泰山' }).first();
    await item.scrollIntoViewIfNeeded();
    await item.click();
    await frame.waitForFunction(() => document.querySelector('#tab-detail .detail') && document.querySelector('#tab-detail .detail').dataset.id === 'taishan', null, { timeout: 15000 });
    const id = await frame.locator('#tab-detail .detail').getAttribute('data-id');
    const quality = await frame.evaluate(() => window.__guide.size());
    report.iframe = { detail: id, quality, childFrame: frameCount >= 2, frameCount };
    check('iframe-actual-child-interaction', id === 'taishan' && frameCount >= 2, report.iframe);
    await page.screenshot({ path: path.join(OUT, 'iframe.png') });
    await page.close(); await context.close(); closeMode();
  }

  if (WANT('mobile')) {
    mode = 'mobile';
    const { context, page } = await open('?q=low', { viewport: { width: 390, height: 844 }, touch: true });
    const cdp = await context.newCDPSession(page);
    await page.click('#btn-expand');
    await page.click('[data-tab="list"]');
    const item = page.locator('.item').filter({ hasText: '曲阜三孔' }).first();
    await item.scrollIntoViewIfNeeded();
    const box = await item.boundingBox();
    const x = box.x + box.width / 2, y = box.y + box.height / 2;
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y, radiusX: 5, radiusY: 5, force: 1, id: 1 }] });
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    await page.waitForFunction(() => document.querySelector('#tab-detail .detail') && document.querySelector('#tab-detail .detail').dataset.id === 'qufu', null, { timeout: 15000 });
    await page.waitForTimeout(700);
    const mobile = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth, bodyWidth: document.body.scrollWidth, sidebar: window.__guide.state().sidebarOpen, detail: document.querySelector('#tab-detail .detail') ? document.querySelector('#tab-detail .detail').dataset.id : null, stage: document.getElementById('stage').getBoundingClientRect().width }));
    check('390px-touch-select-and-no-overflow', mobile.detail === 'qufu' && mobile.scrollWidth <= 390 && mobile.bodyWidth <= 390, { tap: { x, y }, actual: mobile });
    await page.screenshot({ path: path.join(OUT, 'mobile.png') });
    await page.close(); await context.close(); closeMode();
  }

  if (WANT('pixels')) {
    mode = 'pixels';
    const { context, page } = await open('?q=low&stop=4');
    await waitFrames(page, 10);
    await page.evaluate(() => window.__guide.freeze(true));
    await waitFrames(page, 3);
    const a = await page.locator('#gl').screenshot();
    await waitFrames(page, 6);
    const b = await page.locator('#gl').screenshot();
    fs.writeFileSync(path.join(OUT, 'frozen-a.png'), a);
    fs.writeFileSync(path.join(OUT, 'frozen-b.png'), b);
    const p = spawnSync('python', [path.join(OUT, 'pillow_diff.py'), path.join(OUT, 'frozen-a.png'), path.join(OUT, 'frozen-b.png'), path.join(OUT, 'pixels-current.json'), sha0], { encoding: 'utf8' });
    let px = {};
    if (p.status !== 0) {
      check('frozen-real-Pillow-difference', false, { error: 'pillow diff failed', status: p.status, stdout: p.stdout, stderr: p.stderr });
    } else {
      px = JSON.parse(fs.readFileSync(path.join(OUT, 'pixels-current.json'), 'utf8'));
      check('frozen-real-Pillow-difference', px.changedPixels === 0 && px.maxChannelDiff === 0 && px.htmlSha256 === sha0, px);
    }
    report.pixel = px;
    report.pixelToolingHistory = { retainedFailures: ['verify/failed-history/failure-pixels-1798000935883.json', 'verify/failed-history/failure-pixels-1797999221683.json'], note: 'Browser-side PNG Blob createImageBitmap decode throws InvalidStateError; retained as historical tooling exception. Current zero-difference result independently measured by Python Pillow decoding real Playwright screenshots.' };
    await page.close(); await context.close(); closeMode();
  }

  if (WANT('tour')) {
    mode = 'tour';
    const { context, page } = await open('?q=low', { viewport: { width: 640, height: 480 } });
    const initial = await snap(page);
    check('tour-initial-idle', initial.index === -1 && !initial.playing && initial.phase === 'idle', { index: initial.index, playing: initial.playing, phase: initial.phase, detail: initial.detail, counter: initial.counter });
    await page.click('#btn-play');
    await page.waitForFunction(() => { const s = window.__guide.state(); const d = document.querySelector('#tab-detail .detail'); return s.index === 0 && s.playing && s.phase === 'dwell' && d && d.dataset.id === 'taishan'; }, null, { timeout: 120000, polling: 250 });
    const arrived = await snap(page);
    check('tour-first-station-real-button-arrival', arrived.index === 0 && arrived.detail === 'taishan' && arrived.detailName === '泰山' && arrived.playing && arrived.phase === 'dwell', { index: arrived.index, phase: arrived.phase, playing: arrived.playing, detail: arrived.detail, detailName: arrived.detailName, counter: arrived.counter, stopName: arrived.stopName, frames: arrived.frames, avgDt: arrived.avgDt });
    await page.click('#btn-play');
    const atPause = await snap(page);
    await waitFrames(page, 2);
    const pauseA = await snap(page);
    await waitFrames(page, 4);
    const pauseB = await snap(page);
    const camDelta = (a, b) => Math.max.apply(null, ['tx', 'ty', 'tz', 'theta', 'phi', 'dist'].map((k) => Math.abs(a[k] - b[k])));
    const delta = camDelta(pauseA.camera, pauseB.camera);
    const pausedOk = !atPause.playing && atPause.phase === 'idle' && !pauseA.playing && !pauseB.playing && pauseA.phase === 'idle' && pauseB.phase === 'idle' && pauseA.index === atPause.index && pauseB.index === atPause.index && pauseA.detail === atPause.detail && pauseB.detail === atPause.detail && pauseA.progress === 0 && pauseB.progress === 0 && delta < 1e-9 && pauseB.frames > pauseA.frames && atPause.btnState === 'false' && atPause.btnText === '继续导览';
    const pauseEvidence = { atClick: { index: atPause.index, playing: atPause.playing, phase: atPause.phase, progress: atPause.progress, detail: atPause.detail, btnText: atPause.btnText, btnState: atPause.btnState, counter: atPause.counter }, after2Frames: { index: pauseA.index, playing: pauseA.playing, phase: pauseA.phase, progress: pauseA.progress, detail: pauseA.detail, detailName: pauseA.detailName, frames: pauseA.frames, progStyle: pauseA.progStyle }, after6Frames: { index: pauseB.index, playing: pauseB.playing, phase: pauseB.phase, progress: pauseB.progress, detail: pauseB.detail, detailName: pauseB.detailName, frames: pauseB.frames, progStyle: pauseB.progStyle }, cameraDelta: delta, framesAdvanced: pauseB.frames - pauseA.frames, note: 'rAF keeps running while paused; tour index/phase/progress/detail/camera stay frozen' };
    check('tour-real-pause-freezes-state-and-view', pausedOk, pauseEvidence);
    report.tour = { initial, arrivedFirst: arrived, pause: pauseEvidence };
    await page.screenshot({ path: path.join(OUT, 'tour-paused.png') });

    await page.evaluate(() => {
      const g = window.__guide;
      const rec = window.__tourRec = { order: [], stops: [], events: [], startPerf: performance.now(), startWall: Date.now(), done: false, last: null };
      let lastIdx = -99, lastPhase = '';
      function loop() {
        const s = g.state();
        const d = document.querySelector('#tab-detail .detail');
        const detail = d ? d.dataset.id : null;
        if (s.index !== lastIdx || s.phase !== lastPhase) {
          const ev = { t: Math.round(performance.now() - rec.startPerf), index: s.index, phase: s.phase, playing: s.playing, frames: s.frames, detail, progress: Math.round(s.progress * 1000) / 1000 };
          rec.events.push(ev);
          if (s.index !== lastIdx) {
            const dn = d ? d.querySelector('.d-name') : null;
            const name = dn ? Array.prototype.filter.call(dn.childNodes, function (n) { return n.nodeType === 3; }).map(function (n) { return n.textContent; }).join('').trim() : null;
            rec.order.push(s.index);
            rec.stops.push({ index: s.index, id: detail, name, counter: document.getElementById('counter') ? document.getElementById('counter').textContent : null, stopName: document.getElementById('stop-name') ? document.getElementById('stop-name').textContent : null, phase: s.phase, frames: s.frames, t: ev.t });
            lastIdx = s.index;
          }
          lastPhase = s.phase;
          if (s.index === g.stops().length - 1 && !s.playing && s.phase === 'idle') rec.done = true;
        }
        const toast = document.getElementById('toast');
        rec.last = { index: s.index, phase: s.phase, playing: s.playing, frames: s.frames, detail, toast: toast ? toast.textContent : null, toastOn: toast ? toast.classList.contains('is-on') : false };
        requestAnimationFrame(loop);
      }
      requestAnimationFrame(loop);
    });
    await page.click('#btn-play');
    const resumeWallStart = Date.now();
    await page.waitForFunction(() => { const s = window.__guide.state(); return window.__tourRec && window.__tourRec.done && !s.playing && s.index === 19 && s.phase === 'idle'; }, null, { timeout: 1500000, polling: 500 });
    const resumeWallMs = Date.now() - resumeWallStart;
    const endSnap = await snap(page);
    const rec = await page.evaluate(() => ({ order: window.__tourRec.order, stops: window.__tourRec.stops, events: window.__tourRec.events, last: window.__tourRec.last }));
    await page.waitForTimeout(6000);
    const laterSnap = await snap(page);
    const recLater = await page.evaluate(() => ({ order: window.__tourRec.order, last: window.__tourRec.last, eventsLen: window.__tourRec.events.length }));
    await page.screenshot({ path: path.join(OUT, 'tour-final.png') });

    const expectedOrder = stops.map((_, i) => i);
    const orderOk = JSON.stringify(rec.order) === JSON.stringify(expectedOrder);
    const detailSeqOk = rec.stops.length === 20 && rec.stops.every((st, i) => st.index === i && st.id === stops[i].id && st.name === stops[i].name && st.counter === String(i + 1).padStart(2, '0') + ' / 20' && st.stopName === stops[i].name);
    const autoAdvance = [];
    for (let i = 0; i < stops.length - 1; i++) {
      const dwellEv = rec.events.filter((e) => e.index === i && e.phase === 'dwell').pop();
      const nextEv = rec.events.find((e) => e.index === i + 1);
      if (dwellEv && nextEv) autoAdvance.push({ fromIndex: i, fromId: stops[i].id, toIndex: nextEv.index, toId: stops[nextEv.index].id, dwellStartT: dwellEv.t, nextStartT: nextEv.t, dwellWallMs: nextEv.t - dwellEv.t, dwellFrames: nextEv.frames - dwellEv.frames, nextPlaying: nextEv.playing, nextPhase: nextEv.phase });
    }
    const lastDwellEv = rec.events.filter((e) => e.index === 19 && e.phase === 'dwell').pop();
    const endEv = rec.events.filter((e) => e.index === 19 && e.phase === 'idle' && !e.playing).pop();
    const endDwellWallMs = lastDwellEv && endEv ? endEv.t - lastDwellEv.t : null;
    const autoOk = autoAdvance.length === 19 && autoAdvance.every((x) => x.toIndex === x.fromIndex + 1 && x.dwellWallMs > 1000 && x.dwellFrames > 0 && x.nextPlaying === true);
    const toastOk = endSnap.toast === '导览结束 · 已到达最后一站';
    const stopsAtLastAfter6s = laterSnap.index === 19 && !laterSnap.playing && laterSnap.phase === 'idle' && laterSnap.detail === stops[stops.length - 1].id && laterSnap.detailName === stops[stops.length - 1].name && recLater.order.length === 20 && JSON.stringify(recLater.order) === JSON.stringify(expectedOrder) && laterSnap.frames > endSnap.frames;
    report.tour = Object.assign(report.tour, {
      resumeWallMs, order: rec.order, stops: rec.stops, events: rec.events, autoAdvance,
      endDwellWallMs, end: endSnap, after6s: laterSnap, orderAfter6s: recLater.order, framesAdvancedAfterEnd: laterSnap.frames - endSnap.frames,
      expectedOrder, orderOk, detailSeqOk, toastOk,
    });
    check('tour-full-20-station-order-and-detail', orderOk && detailSeqOk, { order: rec.order.map((x) => x + 1), orderOk, detailSeqOk, stops: rec.stops.map((s) => ({ i: s.index + 1, id: s.id, name: s.name, counter: s.counter })), resumeWallMs });
    check('tour-single-station-auto-advance', autoOk, { count: autoAdvance.length, dwellWallMs: autoAdvance.map((x) => x.dwellWallMs), dwellFrames: autoAdvance.map((x) => x.dwellFrames), edges: autoAdvance.map((x) => x.fromId + '->' + x.toId), endDwellWallMs });
    check('tour-last-station-done-stays-no-wrap', orderOk && rec.order.length === 20 && endSnap.index === 19 && !endSnap.playing && endSnap.phase === 'idle' && endSnap.detail === stops[stops.length - 1].id && endSnap.detailName === stops[stops.length - 1].name && toastOk && stopsAtLastAfter6s, { end: { index: endSnap.index, phase: endSnap.phase, playing: endSnap.playing, detail: endSnap.detail, detailName: endSnap.detailName, counter: endSnap.counter, btnText: endSnap.btnText, toast: endSnap.toast, toastOn: endSnap.toastOn, frames: endSnap.frames }, after6s: { index: laterSnap.index, phase: laterSnap.phase, playing: laterSnap.playing, detail: laterSnap.detail, detailName: laterSnap.detailName, frames: laterSnap.frames }, orderAfter6s: recLater.order.map((x) => x + 1), framesAdvancedAfterEnd: laterSnap.frames - endSnap.frames, endDwellWallMs, noWrapToFirstStation: rec.order.filter((x) => x === 0).length === 1 });
    check('tour-sequence-pause-last-stop-no-wrap', pausedOk && orderOk && detailSeqOk && autoOk && toastOk && stopsAtLastAfter6s, { pauseOk: pausedOk, orderOk, detailSeqOk, autoOk, toastOk, stopsAtLastAfter6s });
    await page.close(); await context.close(); closeMode();
  }

  const sha1 = shaOf();
  if (sha1 !== sha0) throw new Error('HTML changed during verification: ' + sha0 + ' -> ' + sha1);
} catch (error) {
  report.exception = { message: error.message, stack: error.stack };
  console.error(error);
} finally {
  await browser.close();
}

const photoEvidence = JSON.parse(fs.readFileSync(path.join(ROOT, 'research/commons-current.json'), 'utf8')).map((m) => ({ id: m.id, bytes: m.bytes, sha256: m.sha256, decoded: m.pixelSize, format: m.format, source: m.pageUrl, artist: m.artist, normalizedArtist: plainAuthor(m.artist), license: m.license, licenseUrl: m.licenseUrl, checkedMeans: 'visual/location/metadata only; not distribution authorization' }));
report.media = { count: photoEvidence.length, checkedMeans: 'photo checked only means visual/location/metadata verification, not authorization', evidence: photoEvidence };
report.mediaAssertionPolicy = {
  author: 'source Commons artist HTML -> strip tags -> decode HTML entities -> collapse whitespace -> remove "No machine-readable author provided." prefix; visible page author must exactly equal "摄影作者：" + normalized author',
  title: 'exact match against embedded title from source metadata',
  photo: 'img complete, naturalWidth 960, naturalHeight 640, data:image/jpeg;base64, alt station name',
  source: 'exact pageUrl match',
  licence: 'visible licence contains source license short name and license href equals normalized https licenseUrl',
  content: 'highlights>=5, tips>=3, all six fields (bestSeason,duration,hours,ticket,booking,transport) exact label+value match against data/stations-20.json',
};
const geo = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/geo/continued/display-osm-filter-audit.json'), 'utf8'));
report.geography = { boundaryAudit: 'research/geo-independent-audit.json', osmAudit: 'data/geo/continued/display-osm-filter-audit.json', osmPassedCounts: Object.fromEntries(Object.entries(geo.filters).map(([k, v]) => [k, v.acceptedGeometryCount])), localProvinceInputsOnly: true };
report.stationCount = stops.length;
const shaFinal = shaOf();
const failedChecks = report.checks.filter((c) => !c.passed);
const passed = RUN_ALL && !report.exception && report.checks.length > 0 && failedChecks.length === 0 && shaFinal === sha0 && manifest.sha256 === sha0;
report.status = passed ? 'passed' : 'incomplete';
report.summary = { passed, totalChecks: report.checks.length, passedChecks: report.checks.length - failedChecks.length, failedChecks: failedChecks.map((c) => ({ id: c.id, mode: c.mode })), stationCount: stops.length, htmlSha256AtStart: sha0, htmlSha256AtEnd: shaFinal, manifestSha256: manifest.sha256, fileUnchangedDuringRun: shaFinal === sha0 };
report.retainedFailures = ['verify/failed-history/static-2026-12-23T04-44-32-413Z.json', 'verify/failed-history/controls-2026-12-23T04-40-17-387Z.json', 'verify/failed-history/embed-2026-12-23T04-40-46-199Z.json', 'verify/failed-history/mobile-2026-12-23T04-41-24-688Z.json', 'verify/failed-history/failure-tour-1798000564229.json', 'verify/failed-history/failure-pixels-1798000935883.json', 'verify/failed-history/failure-pixels-1797999221683.json'];

if (RUN_ALL) {
  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  for (const pair of [['verify/report.json', 'report-before-final-' + stamp + '.json'], ['verify/verification-summary.json', 'verification-summary-before-final-' + stamp + '.json']]) {
    const p = path.join(ROOT, pair[0]);
    if (fs.existsSync(p)) fs.copyFileSync(p, path.join(OUT, 'failed-history', pair[1]));
  }
  fs.writeFileSync(path.join(OUT, 'report.json'), JSON.stringify(report, null, 2));
  const summary = {
    schemaVersion: 2, when: report.when, html: report.html, manifestSha256: manifest.sha256, status: report.status, overallPassed: passed,
    summary: report.summary, stationCount: stops.length,
    checks: report.checks.map((c) => ({ id: c.id, passed: c.passed, mode: c.mode })),
    stationChecks: report.stationChecks.map((s) => ({ index: s.index, id: s.id, name: s.name, ok: s.ok })),
    tour: report.tour ? { resumeWallMs: report.tour.resumeWallMs, order: report.tour.order, orderOk: report.tour.orderOk, detailSeqOk: report.tour.detailSeqOk, autoAdvance: report.tour.autoAdvance, end: report.tour.end, after6s: report.tour.after6s, endDwellWallMs: report.tour.endDwellWallMs, pause: report.tour.pause } : null,
    pixel: report.pixel, media: { count: photoEvidence.length, failedStations: report.stationChecks.filter((s) => !s.ok).map((s) => s.id), warning: 'photo checked means visual/location/metadata verification only, not distribution authorization' },
    geography: report.geography, errors: report.errors, externalHttpRequests: report.externalHttp.length,
    retainedFailures: report.retainedFailures, pixelToolingHistory: report.pixelToolingHistory || null,
    evidencePaths: ['verify/report.json', 'verify/verification-summary.json', 'verify/pixels-current.json', 'verify/frozen-a.png', 'verify/frozen-b.png', 'verify/tour-paused.png', 'verify/tour-final.png'].concat(report.retainedFailures),
  };
  fs.writeFileSync(path.join(OUT, 'verification-summary.json'), JSON.stringify(summary, null, 2));
  fs.writeFileSync(path.join(OUT, 'failed-history', 'final-run-' + stamp + '.json'), JSON.stringify(report, null, 2));
  console.log('FINAL SUMMARY ' + JSON.stringify({ passed, status: report.status, sha256: shaFinal, bytes: bytes0, checks: report.checks.length, failed: failedChecks.map((c) => c.id + '@' + c.mode), stationFailed: report.stationChecks.filter((s) => !s.ok).map((s) => s.id), exception: report.exception ? report.exception.message : null }));
} else {
  fs.writeFileSync(path.join(OUT, 'partial-' + ARGS.join('-') + '.json'), JSON.stringify({ when: report.when, html: report.html, manifest: report.manifest, mode: report.mode, checks: report.checks, stationChecks: report.stationChecks, errors: report.errors, externalHttp: report.externalHttp, exception: report.exception || null, tour: report.tour || null, pixel: report.pixel || null, iframe: report.iframe || null, pinPickEvidence: report.pinPickEvidence || null }, null, 2));
  console.log('PARTIAL SUMMARY ' + JSON.stringify({ mode: report.mode, sha256: sha0, failed: failedChecks.map((c) => c.id + '@' + c.mode), exception: report.exception ? report.exception.message : null }));
}
if (!passed) process.exitCode = 1;
