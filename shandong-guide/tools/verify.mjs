// 核验脚本：逐站检查（实拍照片、地理位置、图钉高亮）、自动导览播放、侧栏收起后操作、闪烁检测、内嵌预览
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const EXE = process.env.BROWSER || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const FILE = path.join(ROOT, 'dist', 'shandong-3d-guide.html');
const base = pathToFileURL(FILE).href;
const OUT = path.join(ROOT, 'shots');
const STOPS_DIR = path.join(OUT, 'stops');
fs.mkdirSync(STOPS_DIR, { recursive: true });
const only = process.argv[2] || 'all'; // all | static | tour | ui | embed

const report = { when: new Date().toISOString(), file: FILE, checks: [], stops: [], tour: null, ui: null, flicker: null, embed: null };
const add = (name, ok, detail) => { report.checks.push({ name, ok: !!ok, detail }); console.log((ok ? 'PASS ' : 'FAIL ') + name + (detail ? ' — ' + (typeof detail === 'string' ? detail : JSON.stringify(detail)) : '')); };

const geo = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'geo', 'shandong_wgs84.json'), 'utf8'));
function inRing(lon, lat, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i][0], yi = ring[i][1], xj = ring[j][0], yj = ring[j][1];
    if ((yi > lat) !== (yj > lat) && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
function inGeom(lon, lat, g) {
  const polys = g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
  for (const poly of polys) {
    if (inRing(lon, lat, poly[0]) && !poly.slice(1).some((h) => inRing(lon, lat, h))) return true;
  }
  return false;
}

// 点到多边形边界的最近距离（km），用于海岸线景点（边界数据较粗，真实岸线在多边形之外）
function distToGeomKm(lon, lat, g) {
  const polys = g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
  const kx = 111.32 * Math.cos((lat * Math.PI) / 180), ky = 110.57;
  let best = Infinity;
  for (const poly of polys) {
    for (const ring of poly) {
      for (let i = 0; i < ring.length; i++) {
        const [x1, y1] = ring[i], [x2, y2] = ring[(i + 1) % ring.length];
        const ax = (x1 - lon) * kx, ay = (y1 - lat) * ky, bx = (x2 - lon) * kx, by = (y2 - lat) * ky;
        const dx = bx - ax, dy = by - ay, dd = dx * dx + dy * dy;
        const t = dd ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / dd)) : 0;
        const d = Math.hypot(ax + dx * t, ay + dy * t);
        if (d < best) best = d;
      }
    }
  }
  return best;
}
const COAST_TOLERANCE_KM = 1.5;

const browser = await chromium.launch({
  executablePath: EXE, headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'],
});
const errors = [];
async function open(query, viewport = { width: 1440, height: 900 }) {
  const page = await browser.newPage({ viewport, deviceScaleFactor: 1 });
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
  await page.goto(base + query);
  await page.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 90000 });
  await page.waitForTimeout(800);
  return page;
}
const frames = (page, n) => page.evaluate((k) => new Promise((res) => { let c = 0; const f = () => (++c >= k ? res() : requestAnimationFrame(f)); requestAnimationFrame(f); }), n);
const stageClip = (page) => page.evaluate(() => { const r = document.getElementById('stage').getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), width: Math.round(r.width), height: Math.round(r.height) }; });

// ---------- 1. 逐站静态核验 ----------
if (only === 'all' || only === 'static') {
  const page = await open('?q=low');
  const stops = await page.evaluate(() => window.__guide.stops());
  report.stopCount = stops.length;
  const clip = await stageClip(page);
  for (let i = 0; i < stops.length; i++) {
    const s = stops[i];
    await page.evaluate((k) => window.__guide.goto(k, false), i);
    await frames(page, 26);
    const pins = await page.evaluate(() => window.__guide.pins());
    const me = pins.find((p) => p.id === s.id);
    const others = pins.filter((p) => p.id !== s.id);
    const detail = await page.evaluate(() => {
      const art = document.querySelector('#tab-detail .detail');
      const img = art && art.querySelector('.d-photo img');
      const link = art && art.querySelector('.d-foot a[href*="wikimedia.org"]');
      return {
        id: art ? art.dataset.id : null,
        name: art ? (art.querySelector('.d-name') && art.querySelector('.d-name').childNodes[0].textContent.trim()) : null,
        where: art ? (art.querySelector('.where b') || {}).textContent : null,
        coord: art ? (art.querySelector('.where span') || {}).textContent : null,
        hasImg: !!img, imgLoaded: !!img && img.complete && img.naturalWidth > 0, imgW: img ? img.naturalWidth : 0, imgH: img ? img.naturalHeight : 0,
        imgSrcOk: !!img && img.src.startsWith('data:image/jpeg;base64,'),
        credit: link ? link.getAttribute('href') : null,
        caption: art ? ((art.querySelector('.cap-text') || {}).textContent || '') : '',
        highlights: art ? art.querySelectorAll('.hl li').length : 0,
        tips: art ? art.querySelectorAll('.tips li').length : 0,
        counter: document.getElementById('counter').textContent,
      };
    });
    const city = geo.cities.find((c) => c.name === s.city);
    const inCity = city ? inGeom(s.lon, s.lat, city.geometry) : false;
    const otherCity = geo.cities.find((c) => c.name !== s.city && inGeom(s.lon, s.lat, c.geometry));
    const coastKm = city && !inCity ? distToGeomKm(s.lon, s.lat, city.geometry) : 0;
    const geoOk = inCity || (coastKm <= COAST_TOLERANCE_KM && !otherCity);
    const cx = clip.width / 2, cy = clip.height / 2;
    const row = {
      index: i + 1, id: s.id, name: s.name, tier: s.tier, city: s.city, lon: s.lon, lat: s.lat,
      geo: { inCity, coastKm: +coastKm.toFixed(2), geoOk, city: city ? city.name : null, otherCity: otherCity ? otherCity.name : null },
      pin: me,
      highlight: {
        activeGlow: me.act > 0.98 && me.headEmissive > 1.5 && me.coreOpacity > 0.5 && me.beamAlpha > 0.5 && me.rings.some((r) => r > 0.05),
        othersOff: others.every((p) => p.act < 0.02 && p.headEmissive < 0.6 && p.coreOpacity < 0.02 && p.beamAlpha < 0.02 && !p.labelActive),
        labelActive: me.labelActive && me.labelShown,
        inView: me.inView,
        centered: Math.abs(me.headScreen.x - cx) < clip.width * 0.3 && Math.abs(me.headScreen.y - cy) < clip.height * 0.35,
      },
      detail,
    };
    row.ok = row.geo.geoOk && row.highlight.activeGlow && row.highlight.othersOff && row.highlight.labelActive && row.highlight.inView && row.highlight.centered
      && detail.id === s.id && detail.name === s.name && detail.hasImg && detail.imgLoaded && detail.imgSrcOk && !!detail.credit && detail.highlights >= 3 && detail.tips >= 3;
    report.stops.push(row);
    await page.screenshot({ path: path.join(STOPS_DIR, String(i + 1).padStart(2, '0') + '_stage.png'), clip });
    const photo = page.locator('#tab-detail .d-photo');
    if (await photo.count()) await photo.screenshot({ path: path.join(STOPS_DIR, String(i + 1).padStart(2, '0') + '_photo.png') });
    console.log((row.ok ? 'PASS ' : 'FAIL ') + 'stop ' + (i + 1) + ' ' + s.name + ' | geo:' + (inCity ? 'ok' : geoOk ? 'coastal ' + row.geo.coastKm + 'km' : 'BAD(' + (row.geo.otherCity || 'none') + ')') + ' glow:' + row.highlight.activeGlow + ' othersOff:' + row.highlight.othersOff + ' photo:' + detail.imgLoaded + ' ' + detail.imgW + 'x' + detail.imgH);
  }
  add('逐站静态核验全部通过', report.stops.every((r) => r.ok), report.stops.filter((r) => !r.ok).map((r) => r.name));
  await page.close();
}

// ---------- 2. 自动导览逐站播放 ----------
if (only === 'all' || only === 'tour') {
  const page = await open('?q=low&autoplay=1');
  const n = await page.evaluate(() => window.__guide.stops().length);
  const ids = await page.evaluate(() => window.__guide.stops().map((s) => s.id));
  // 页面内逐帧记录：软件渲染下 Node 端 evaluate 可能很慢，外部轮询会漏站
  await page.evaluate(() => {
    const g = window.__guide;
    const rec = (window.__tourLog = { frames: 0, order: [], checks: {}, log: [], done: false });
    let last = -1, lastKey = '';
    const f = () => {
      const s = g.state();
      const key = s.index + '|' + s.phase + '|' + s.playing;
      if (key !== lastKey) { rec.log.push({ index: s.index + 1, phase: s.phase, playing: s.playing }); lastKey = key; }
      if (s.index !== last) { rec.order.push(s.index + 1); last = s.index; }
      if (s.phase === 'dwell' && s.progress > 0.3 && !rec.checks[s.index]) {
        const act = g.pins().find((p) => p.act > 0.9);
        rec.checks[s.index] = { index: s.index + 1, active: act ? act.id : null, act: act ? act.act : 0 };
      }
      rec.frames++;
      if (!s.playing && s.phase === 'idle' && rec.frames > 20) { rec.done = true; return; }
      requestAnimationFrame(f);
    };
    requestAnimationFrame(f);
  });
  await page.waitForFunction(() => window.__tourLog && window.__tourLog.done, null, { timeout: 20 * 60 * 1000 });
  const rec = await page.evaluate(() => window.__tourLog);
  const fin = await page.evaluate(() => window.__guide.state());
  const expected = Array.from({ length: n }, (_, i) => i + 1);
  const checkList = Object.values(rec.checks).sort((a, b) => a.index - b.index);
  const eachActive = checkList.every((c) => c.active === ids[c.index - 1] && c.act > 0.9);
  report.tour = { order: rec.order, visited: rec.order.length, expected: n, eachStopActivePin: eachActive, activeChecks: checkList.length, finished: !fin.playing && fin.index === n - 1, log: rec.log, checks: checkList, frames: rec.frames };
  add('自动导览按顺序逐站播放', JSON.stringify(rec.order) === JSON.stringify(expected), '共 ' + rec.order.length + '/' + n + ' 站');
  add('导览到每站时该图钉自身发光', eachActive && checkList.length === n, '核验 ' + checkList.length + ' 站');
  add('导览结束后停在最后一站', report.tour.finished);
  await page.close();
}

// ---------- 3. 侧栏收起后仍可操作 ----------
if (only === 'all' || only === 'ui') {
  const page = await open('?q=low&stop=4');
  const before = await page.evaluate(() => ({ size: window.__guide.size(), cam: window.__guide.camera(), st: window.__guide.state() }));
  await page.click('#btn-collapse');
  await page.waitForFunction(() => window.__guide.size().w > 1300, null, { timeout: 40000 });
  await frames(page, 6);
  const after = await page.evaluate(() => {
    const r = document.getElementById('stage').getBoundingClientRect();
    const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return { size: window.__guide.size(), st: window.__guide.state(), stageW: r.width, centerEl: el ? (el.id || el.className || el.tagName) : null, sidebarW: document.getElementById('sidebar').getBoundingClientRect().width };
  });
  add('收起侧栏后地图铺满', after.st.sidebarOpen === false && after.sidebarW < 2 && after.stageW > before.size.w + 200 && after.centerEl === 'gl', { before: before.size.w, after: after.stageW });
  const clip = await stageClip(page);
  // 起点避开图钉（点在图钉上不会触发拖动）
  const cx = clip.x + clip.width * 0.78, cy = clip.y + clip.height * 0.76;
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  for (let k = 1; k <= 12; k++) await page.mouse.move(cx + k * 14, cy + k * 6, { steps: 2 });
  await page.mouse.up();
  await frames(page, 20);
  const dragged = await page.evaluate(() => window.__guide.camera());
  add('收起侧栏后拖动平移生效', Math.hypot(dragged.tx - before.cam.tx, dragged.tz - before.cam.tz) > 1, { dx: +(dragged.tx - before.cam.tx).toFixed(2), dz: +(dragged.tz - before.cam.tz).toFixed(2) });
  await page.mouse.move(cx, cy);
  await page.mouse.wheel(0, -600);
  await frames(page, 25);
  const zoomed = await page.evaluate(() => window.__guide.camera());
  add('收起侧栏后滚轮缩放生效', zoomed.dist < dragged.dist - 2, { before: +dragged.dist.toFixed(1), after: +zoomed.dist.toFixed(1) });
  // 点击地图上某个图钉的标签
  const target = await page.evaluate(() => { const pins = window.__guide.pins(); const p = pins.find((x) => x.id === 'qufu'); const r = document.getElementById('stage').getBoundingClientRect(); return { x: r.left + p.headScreen.x, y: r.top + p.headScreen.y, id: p.id, inView: p.inView }; });
  await page.evaluate(() => window.__guide.overview());
  await page.waitForFunction(() => !window.__guide.camera().animating, null, { timeout: 40000 });
  await frames(page, 30);
  const t2 = await page.evaluate(() => { const pins = window.__guide.pins(); const p = pins.find((x) => x.id === 'qufu'); const r = document.getElementById('stage').getBoundingClientRect(); return { x: r.left + p.headScreen.x, y: r.top + p.headScreen.y }; });
  await page.mouse.click(t2.x, t2.y);
  await frames(page, 40);
  const picked = await page.evaluate(() => ({ st: window.__guide.state(), name: document.querySelector('#tab-detail .d-name') ? document.querySelector('#tab-detail .d-name').childNodes[0].textContent.trim() : null, detailId: (document.querySelector('#tab-detail .detail') || {}).dataset ? document.querySelector('#tab-detail .detail').dataset.id : null }));
  add('收起侧栏后点击图钉可切换站点', picked.st.index === 4 && picked.detailId === 'qufu', picked);
  // 展开侧栏
  await page.click('#btn-expand');
  await page.waitForFunction(() => window.__guide.size().w < 1100, null, { timeout: 40000 });
  await frames(page, 6);
  const reopened = await page.evaluate(() => ({ st: window.__guide.state(), w: window.__guide.size().w }));
  add('可重新展开侧栏', reopened.st.sidebarOpen === true && Math.abs(reopened.w - before.size.w) < 3, { w: reopened.w });
  report.ui = { before, after, dragged, zoomed, picked, reopened, target };
  await page.close();
}

// ---------- 4. 闪烁检测 ----------
if (only === 'all' || only === 'ui') {
  const page = await open('?q=low&stop=4');
  await frames(page, 50);
  const clip = await stageClip(page);
  const read = () => page.evaluate(() => [...document.querySelectorAll('.pin-label, .place-label')].map((e) => e.style.transform));
  const l1 = await read(); await frames(page, 12); const l2 = await read();
  add('相机静止时标签位置稳定（无抖动）', JSON.stringify(l1) === JSON.stringify(l2), l1.filter((v, i) => v !== l2[i]).length + ' 个标签发生变化');
  await page.evaluate(() => window.__guide.freeze(true));
  await frames(page, 30);
  const a = await page.screenshot({ clip }); await frames(page, 8); const b = await page.screenshot({ clip });
  add('冻结动画后连续帧像素完全一致（无闪烁）', Buffer.compare(a, b) === 0, 'PNG 字节' + (Buffer.compare(a, b) === 0 ? '相同' : '不同'));
  await page.evaluate(() => window.__guide.freeze(false));
  // 切换站点时发光强度平滑过渡
  const samples = await page.evaluate(() => new Promise((res) => {
    const out = []; const g = window.__guide;
    g.goto(4, true);
    let n = 0;
    const f = () => {
      const pins = g.pins();
      const a = pins.find((p) => p.id === 'taishan'), b = pins.find((p) => p.id === 'qufu');
      const c = g.camera();
      out.push({ a: a.act, b: b.act, e: b.headEmissive, dist: c.dist, anim: c.animating });
      if (++n < 150 && (c.animating || b.act < 0.999)) requestAnimationFrame(f); else res(out);
    };
    requestAnimationFrame(f);
  }));
  let monoB = true, monoA = true, maxStep = 0;
  for (let i = 1; i < samples.length; i++) {
    const db = samples[i].b - samples[i - 1].b, da = samples[i].a - samples[i - 1].a;
    if (db < -1e-6) monoB = false;
    if (da > 1e-6) monoA = false;
    maxStep = Math.max(maxStep, Math.abs(db));
  }
  add('切换站点时新图钉发光单调增强、旧图钉单调熄灭（无跳变闪烁）', monoB && monoA && maxStep < 0.35, { frames: samples.length, maxStep: +maxStep.toFixed(3) });
  await frames(page, 30);
  const settled = await page.evaluate(() => { const p = window.__guide.pin('qufu'); return { act: p.act, em: p.headEmissive, rings: p.rings }; });
  add('飞行结束后仅新站发光', settled.act > 0.98 && settled.em > 1.5, settled);
  // 侧栏收起过渡中画面不黑屏、尺寸单调变化
  const trans = await page.evaluate(() => new Promise((res) => {
    const out = []; const c = document.getElementById('gl');
    window.__guide.setSidebar(false);
    let n = 0;
    const f = () => { out.push({ w: c.width, h: c.height, sw: document.getElementById('sidebar').getBoundingClientRect().width }); if (++n < 40) requestAnimationFrame(f); else res(out); };
    requestAnimationFrame(f);
  }));
  let mono = true; for (let i = 1; i < trans.length; i++) if (trans[i].w < trans[i - 1].w) mono = false;
  await page.waitForTimeout(500);
  const mid = await page.screenshot({ clip: await stageClip(page) });
  add('侧栏收起过渡中画布尺寸单调变化', mono && trans[trans.length - 1].w > trans[0].w, { from: trans[0].w, to: trans[trans.length - 1].w });
  fs.writeFileSync(path.join(OUT, 'after_collapse.png'), mid);
  const st = await page.evaluate(() => window.__guide.state());
  report.flicker = { labels: l1.length, samples: samples.length, maxStep, transition: trans, frameStats: st };
  await page.close();
}

// ---------- 5. 内嵌预览（iframe） ----------
if (only === 'all' || only === 'embed') {
  const wrap = path.join(OUT, 'embed.html');
  fs.writeFileSync(wrap, '<!DOCTYPE html><meta charset="utf-8"><body style="margin:0;background:#222"><iframe id="f" src="' + pathToFileURL(FILE).href + '?q=low" style="width:600px;height:420px;border:0;display:block"></iframe>');
  const page = await browser.newPage({ viewport: { width: 640, height: 460 }, deviceScaleFactor: 1 });
  page.on('pageerror', (e) => errors.push('embed pageerror: ' + e.message));
  await page.goto(pathToFileURL(wrap).href);
  const fr = page.frameLocator('#f');
  // file:// 下父页面与 iframe 属于不同源，不能读 contentWindow，改用 Playwright 的帧接口
  let frame = null;
  for (let i = 0; i < 150 && !frame; i++) { frame = page.frames().find((x) => x !== page.mainFrame()) || null; if (!frame) await page.waitForTimeout(200); }
  if (!frame) throw new Error('未找到内嵌 iframe');
  await frame.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 90000 });
  await page.waitForTimeout(1200);
  const st = await frame.evaluate(() => ({ st: window.__guide.state(), size: window.__guide.size(), cam: window.__guide.camera() }));
  const box = await page.locator('#f').boundingBox();
  const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
  await page.mouse.move(cx, cy); await page.mouse.down();
  for (let k = 1; k <= 10; k++) await page.mouse.move(cx + k * 10, cy + k * 4, { steps: 2 });
  await page.mouse.up();
  await page.waitForTimeout(600);
  const cam2 = await frame.evaluate(() => window.__guide.camera());
  add('内嵌 iframe（600×420）可正常渲染', st.size.w === 600 && st.size.h === 420, st.size);
  add('窄屏内嵌时侧栏自动收起且地图可拖动', st.st.sidebarOpen === false && Math.hypot(cam2.tx - st.cam.tx, cam2.tz - st.cam.tz) > 0.5, { moved: +Math.hypot(cam2.tx - st.cam.tx, cam2.tz - st.cam.tz).toFixed(2) });
  await page.screenshot({ path: path.join(OUT, 'embed.png') });
  report.embed = { st, cam2 };
  await page.close();
}

add('运行期间无 JS 报错', errors.length === 0, errors.slice(0, 5));
report.errors = errors;
// 单独跑某一模式时，与上一次完整报告合并，避免覆盖掉其他模式的结论
const OUTJSON = path.join(OUT, 'verify.json');
if (only !== 'all' && fs.existsSync(OUTJSON)) {
  try {
    const prev = JSON.parse(fs.readFileSync(OUTJSON, 'utf8'));
    if (only !== 'static') { report.stops = prev.stops || report.stops; report.stopCount = prev.stopCount; }
    if (only !== 'tour') report.tour = prev.tour ?? report.tour;
    if (only !== 'ui') { report.ui = prev.ui ?? report.ui; report.flicker = prev.flicker ?? report.flicker; }
    if (only !== 'embed') report.embed = prev.embed ?? report.embed;
    const mine = new Set(report.checks.map((c) => c.name));
    report.checks = [...(prev.checks || []).filter((c) => !mine.has(c.name)), ...report.checks];
    report.errors = [...new Set([...(prev.errors || []), ...errors])];
  } catch (e) { console.log('合并上一次报告失败：' + e.message); }
}
fs.writeFileSync(OUTJSON, JSON.stringify(report, null, 1));
console.log('\nchecks', report.checks.filter((c) => c.ok).length + '/' + report.checks.length, 'passed');
await browser.close();
