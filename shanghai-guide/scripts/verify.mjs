// 验收脚本：逐站导览、照片与来源、图钉高亮、地理位置、侧栏收起后的地图操作、闪烁检测、嵌入与移动端
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import sharp from 'sharp';
import { BASEMAP } from '../src/data/basemap.js';
import { ATTRACTIONS, TOUR_ORDER } from '../src/data/attractions.js';

const ROOT = path.resolve(import.meta.dirname, '..');
process.chdir(ROOT);
const file = path.join(ROOT, 'dist/shanghai-3d-guide.html');
const url = 'file:///' + file.replace(/\\/g, '/');
const report = { generated: new Date().toISOString(), geo: [], stations: [], interaction: {}, flicker: {}, tour: {}, embed: {}, mobile: {}, issues: [] };
const issue = (m) => { report.issues.push(m); console.log('ISSUE:', m); };

// ---------- 1. 地理位置（离线） ----------
function inRing(x, z, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i][0], zi = ring[i][1], xj = ring[j][0], zj = ring[j][1];
    if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}
const riverPoly = BASEMAP.river.L.concat(BASEMAP.river.R.slice().reverse());
const creekPoly = BASEMAP.suzhou.L.concat(BASEMAP.suzhou.R.slice().reverse());
for (const a of ATTRACTIONS) {
  const X = Math.round(a.x * 100), Z = Math.round(a.z * 100);
  const dist = BASEMAP.districts.find((d) => d.rings.some((r) => inRing(X, Z, r)));
  const inRiver = inRing(X, Z, riverPoly), inCreek = inRing(X, Z, creekPoly);
  const ok = dist && a.district.includes(dist.name.replace(/区$/, '')) && (a.id === 'waibaidu_bridge' || (!inRiver && !inCreek));
  report.geo.push({ id: a.id, name: a.name, lat: a.lat, lng: a.lng, district_field: a.district, district_polygon: dist ? dist.name : null, in_river: inRiver, in_creek: inCreek, ok: !!ok });
  if (!ok) issue('地理位置: ' + a.id + ' 落在 ' + (dist ? dist.name : '陆地外') + (inRiver ? ' / 黄浦江内' : '') + (inCreek ? ' / 苏州河内' : ''));
}

// ---------- 浏览器 ----------
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
await page.goto(url, { timeout: 90000, waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => window.__guide && document.querySelector('#loading.done'), null, { timeout: 90000 });
await page.waitForTimeout(800);
const tierHeights = await page.evaluate(() => { const h = {}; for (const p of window.__guide.map.pins) h[p.tier.name] = p.tier.height; return h; });
report.tier_heights = tierHeights;

// ---------- 2. 逐站导览 ----------
await page.evaluate(() => window.__guide.play());
for (let i = 0; i < TOUR_ORDER.length; i++) {
  await page.evaluate((k) => window.__guide.goto(k), i);
  await page.waitForFunction(() => { const g = window.__guide; return !g.info().flight && g.tour.phase === 'dwell'; }, null, { timeout: 120000 });
  await page.waitForFunction(() => { const g = window.__guide; const id = g.info().selected; const p = g.map.pinById(id); return p && p.glow > 0.9; }, null, { timeout: 60000 });
  await page.waitForTimeout(300);
  const r = await page.evaluate((k) => {
    const g = window.__guide, info = g.info(), a = g.state.list[k];
    const pin = info.pins.find((p) => p.id === a.id);
    const others = info.pins.filter((p) => p.id !== a.id);
    const img = document.querySelector('#detail-view .dt-photo img');
    const credit = document.querySelector('#detail-view .dt-credit');
    const link = credit ? credit.querySelector('a[href*="commons.wikimedia.org/wiki/File:"]') : null;
    const proj = g.map.project(a.id);
    const cv = document.querySelector('#gl').getBoundingClientRect();
    const el = g.map.pinById(a.id).el;
    return {
      i: k, id: a.id, name: a.name, tier: a.tier, selected: info.selected, playing: info.playing,
      glow: pin.glow, emissive: pin.emissive, halo: pin.halo, beam: pin.beam, ripple: pin.ripple, label_shown: pin.label, label_active: el.classList.contains('active'),
      max_other_glow: Math.max(...others.map((p) => p.glow)),
      pin_x: pin.x, pin_z: pin.z, target: info.camera.target, dist: info.camera.dist,
      screen: { x: Math.round(proj.x), y: Math.round(proj.y), in_view: proj.x > 30 && proj.x < cv.width - 30 && proj.y > 30 && proj.y < cv.height - 30 },
      photo: img ? { complete: img.complete, w: img.naturalWidth, h: img.naturalHeight, src_ok: img.src.startsWith('data:image/') } : null,
      credit_text: credit ? credit.textContent.slice(0, 90) : '', source_link: link ? link.href : null,
      title: document.querySelector('.dt-title') ? document.querySelector('.dt-title').firstChild.textContent : '',
      highlights: document.querySelectorAll('#detail-view .dt-list:not(.tips) li').length, tips: document.querySelectorAll('#detail-view .dt-list.tips li').length
    };
  }, i);
  const targetOk = Math.hypot(r.target[0] - r.pin_x, r.target[2] - r.pin_z) < 0.05;
  r.checks = {
    glow_on: r.glow > 0.9 && r.emissive > 1.0 && r.halo > 0.1 && r.beam > 0.1 && r.ripple,
    others_off: r.max_other_glow < 0.05,
    label: r.label_shown && r.label_active,
    camera_on_pin: targetOk && r.screen.in_view,
    photo: !!r.photo && r.photo.complete && r.photo.w >= 400 && r.photo.src_ok,
    credit: !!r.source_link && r.credit_text.includes('Wikimedia Commons'),
    title: r.title === r.name, content: r.highlights >= 3 && r.tips >= 3
  };
  r.ok = Object.values(r.checks).every(Boolean);
  report.stations.push(r);
  if (!r.ok) issue('第 ' + (i + 1) + ' 站 ' + r.name + ' 未通过: ' + Object.entries(r.checks).filter(([, v]) => !v).map(([k]) => k).join(','));
  await page.screenshot({ path: 'shots/station_' + String(i).padStart(2, '0') + '.png' });
}
await page.evaluate(() => window.__guide.pause());

// ---------- 3. 侧栏收起后仍可操作地图 ----------
await page.evaluate(() => window.__guide.goto(8));
await page.waitForFunction(() => !window.__guide.info().flight, null, { timeout: 120000 });
await page.waitForTimeout(500);
await page.click('#sb-toggle');
await page.waitForFunction(() => document.querySelector('#sidebar').getBoundingClientRect().width <= 1 && document.querySelector('#gl').getBoundingClientRect().width > 1438, null, { timeout: 15000 });
const before = await page.evaluate(() => { const i = window.__guide.info(); const cv = document.querySelector('#gl').getBoundingClientRect(); const sb = document.querySelector('#sidebar').getBoundingClientRect(); return { sidebar: i.sidebar, canvasW: Math.round(cv.width), canvasRight: Math.round(cv.right), sbW: Math.round(sb.width), target: i.camera.target, dist: i.camera.dist, tourcard: document.querySelector('#tourcard').classList.contains('show') }; });
// 拖动平移
await page.mouse.move(500, 420); await page.mouse.down(); await page.mouse.move(380, 360, { steps: 8 }); await page.mouse.up();
await page.waitForTimeout(500);
const afterDrag = await page.evaluate(() => { const i = window.__guide.info(); return { target: i.camera.target, dist: i.camera.dist }; });
// 滚轮缩放
await page.mouse.move(500, 420); await page.mouse.wheel(0, -600);
await page.waitForTimeout(600);
const afterWheel = await page.evaluate(() => { const i = window.__guide.info(); return { target: i.camera.target, dist: i.camera.dist }; });
// 右键旋转
await page.mouse.move(500, 420); await page.mouse.down({ button: 'right' }); await page.mouse.move(600, 430, { steps: 8 }); await page.mouse.up({ button: 'right' });
await page.waitForTimeout(500);
const afterRot = await page.evaluate(() => { const i = window.__guide.info(); return { az: i.camera.az, pol: i.camera.pol }; });
const azBefore = report.stations[8].target ? null : null;
// 点击图钉（用投影坐标）
const pt = await page.evaluate(() => { const g = window.__guide; const a = g.state.list[9]; const p = g.map.project(a.id); const cv = document.querySelector('#gl').getBoundingClientRect(); return { x: cv.left + p.x, y: cv.top + p.y - 20, id: a.id }; });
await page.mouse.click(pt.x, pt.y);
await page.waitForTimeout(900);
const afterClick = await page.evaluate(() => { const i = window.__guide.info(); return { selected: i.selected, tourcard: document.querySelector('#tourcard').classList.contains('show'), sidebar: i.sidebar }; });
const panMoved = Math.hypot(afterDrag.target[0] - before.target[0], afterDrag.target[2] - before.target[2]);
report.interaction = {
  sidebar_closed: before.sidebar === false, canvas_full_width: before.canvasW >= 1400 && before.sbW <= 1, canvas_w: before.canvasW, sidebar_w: before.sbW, tourcard_shown: before.tourcard,
  pan_delta_km: +panMoved.toFixed(3), pan_ok: panMoved > 0.2,
  zoom_before: before.dist, zoom_after: afterWheel.dist, zoom_ok: afterWheel.dist < before.dist * 0.9,
  rotate_az: afterRot.az, rotate_ok: Math.abs(afterRot.az - (-0.95)) > 0.02 || Math.abs(afterRot.pol - 1.05) > 0.02,
  click_pin: afterClick
};
const I = report.interaction;
if (!(I.sidebar_closed && I.canvas_full_width && I.pan_ok && I.zoom_ok && I.rotate_ok && I.tourcard_shown)) issue('侧栏收起后的地图操作异常: ' + JSON.stringify(I));
if (afterClick.selected !== pt.id) issue('收起侧栏后点击图钉未选中: ' + JSON.stringify(afterClick));
await page.screenshot({ path: 'shots/collapsed.png' });
await page.click('#sb-toggle');
await page.waitForFunction(() => document.querySelector('#sidebar').getBoundingClientRect().width >= 400 && Math.abs(document.querySelector('#gl').getBoundingClientRect().width - 1030) < 2, null, { timeout: 15000 });

// ---------- 4. 闪烁检测 ----------
async function raw(buf) { const { data, info } = await sharp(buf).raw().toBuffer({ resolveWithObject: true }); return { data, w: info.width, h: info.height }; }
function diffStats(A, B, block = 16) {
  let changed = 0, big = 0; const bw = Math.ceil(A.w / block), bh = Math.ceil(A.h / block); const blocks = new Float32Array(bw * bh);
  for (let y = 0; y < A.h; y++) {
    for (let x = 0; x < A.w; x++) {
      const k = (y * A.w + x) * 3;
      const d = Math.max(Math.abs(A.data[k] - B.data[k]), Math.abs(A.data[k + 1] - B.data[k + 1]), Math.abs(A.data[k + 2] - B.data[k + 2]));
      if (d > 10) { changed++; const bi = Math.floor(y / block) * bw + Math.floor(x / block); blocks[bi]++; if (d > 70) big++; }
    }
  }
  let maxBlock = 0;
  for (let i = 0; i < blocks.length; i++) maxBlock = Math.max(maxBlock, blocks[i] / (block * block));
  return { changed: +(changed / (A.w * A.h)).toFixed(5), big: +(big / (A.w * A.h)).toFixed(5), max_block_changed: +maxBlock.toFixed(3) };
}
const clip = { x: 0, y: 0, width: 1030, height: 900 };
await page.evaluate(() => { const g = window.__guide; g.goto(23); });
await page.waitForFunction(() => !window.__guide.info().flight, null, { timeout: 120000 });
await page.evaluate(() => { const g = window.__guide; g.pause(); g.map.controls.autoRotate = false; });
await page.waitForTimeout(800);
// (a) 静止相机：除当前图钉的光晕/波纹外，其余像素应完全静止
const s1 = await raw(await page.screenshot({ clip }));
await page.waitForTimeout(120);
const s2 = await raw(await page.screenshot({ clip }));
const still = diffStats(s1, s2);
// (b) 无当前图钉、无镜头或呼吸动画时：画面应完全静止，能直接暴露 z-fighting 等闪烁
await page.evaluate(() => { const g = window.__guide; g.map.setActive(null); });
await page.waitForFunction(() => Math.max(...window.__guide.info().pins.map((p) => p.glow)) < 0.001, null, { timeout: 90000 });
await page.waitForTimeout(500);
const f0 = await raw(await page.screenshot({ clip }));
await page.waitForTimeout(200);
const f1 = await raw(await page.screenshot({ clip }));
await page.waitForTimeout(200);
const f2 = await raw(await page.screenshot({ clip }));
const quiet1 = diffStats(f0, f1), quiet2 = diffStats(f1, f2);
const worst = { changed: Math.max(quiet1.changed, quiet2.changed), big: Math.max(quiet1.big, quiet2.big), max_block_changed: Math.max(quiet1.max_block_changed, quiet2.max_block_changed) };
report.flicker = { still_camera: still, quiet_camera_worst: worst, ok: still.changed < 0.02 && worst.changed < 0.002 && worst.max_block_changed < 0.3 };
if (!report.flicker.ok) issue('闪烁检测未通过: ' + JSON.stringify(report.flicker));

// ---------- 5. 自动导览自动推进与结束 ----------
await page.evaluate(() => { const g = window.__guide; g.setTier(0); g.goto(0); });
await page.waitForFunction(() => window.__guide.tour.phase === 'dwell', null, { timeout: 120000 });
await page.evaluate(() => window.__guide.play());
const t0 = Date.now();
await page.waitForFunction(() => window.__guide.tour.i >= 2, null, { timeout: 120000 });
const advanced = Date.now() - t0;
await page.evaluate(() => { const g = window.__guide; g.goto(g.state.list.length - 1); });
await page.waitForFunction(() => window.__guide.tour.phase === 'done' && !window.__guide.tour.playing, null, { timeout: 120000 });
const endState = await page.evaluate(() => { const i = window.__guide.info(); return { playing: i.playing, phase: i.phase, i: i.i, btn: document.querySelector('#btn-play').textContent, count: document.querySelector('#tour-count').textContent }; });
report.tour = { auto_advance_ms_for_2_stops: advanced, end_state: endState, ok: advanced > 15000 && advanced < 40000 && endState.phase === 'done' && !endState.playing };
if (!report.tour.ok) issue('自动导览推进/结束异常: ' + JSON.stringify(report.tour));
console.log('进度：逐站=' + report.stations.filter((s) => s.ok).length + '/' + report.stations.length + '；地理位置=' + report.geo.filter((g) => g.ok).length + '/' + report.geo.length + '；自动推进完成');

// ---------- 6. 嵌入（iframe）与移动端 ----------
const wrap = path.resolve('shots/embed-wrapper.html');
fs.writeFileSync(wrap, '<!doctype html><meta charset="utf-8"><body style="margin:0;background:#222"><iframe id="f" src="' + url + '?embed=1" style="width:960px;height:600px;border:0;display:block;margin:20px auto"></iframe>');
const p2 = await browser.newPage({ viewport: { width: 1000, height: 640 } });
const err2 = [];
p2.on('pageerror', (e) => err2.push(e.message));
await p2.goto('file:///' + wrap.replace(/\\/g, '/'), { timeout: 90000, waitUntil: 'domcontentloaded' });
await p2.waitForFunction(() => { const f = document.getElementById('f'); return f && f.contentWindow && f.contentWindow.__guide && f.contentWindow.document.querySelector('#loading.done'); }, null, { timeout: 90000 });
await p2.waitForTimeout(1200);
const emb = await p2.evaluate(() => { const w = document.getElementById('f').contentWindow; const i = w.__guide.info(); return { sidebar: i.sidebar, pins: i.pins.length, canvas: [w.document.querySelector('#gl').width, w.document.querySelector('#gl').height] }; });
await p2.screenshot({ path: 'shots/embed.png' });
report.embed = { ...emb, errors: err2, ok: emb.pins === 24 && emb.sidebar === false && err2.length === 0 };
if (!report.embed.ok) issue('嵌入模式异常: ' + JSON.stringify(report.embed));
await p2.close();
const p3 = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
await p3.goto(url + '?i=0', { timeout: 90000, waitUntil: 'domcontentloaded' });
await p3.waitForFunction(() => window.__guide && document.querySelector('#loading.done'), null, { timeout: 90000 });
await p3.waitForTimeout(1200);
const mob = await p3.evaluate(() => { const cv = document.querySelector('#gl').getBoundingClientRect(); const sb = document.querySelector('#sidebar').getBoundingClientRect(); return { canvas: [Math.round(cv.width), Math.round(cv.height)], sidebar: [Math.round(sb.width), Math.round(sb.height)], overflowX: document.documentElement.scrollWidth > window.innerWidth }; });
await p3.screenshot({ path: 'shots/mobile.png' });
report.mobile = { ...mob, ok: !mob.overflowX && mob.sidebar[1] > 200 };
if (!report.mobile.ok) issue('移动端布局异常: ' + JSON.stringify(report.mobile));
await p3.close();

report.console_errors = errors;
if (errors.length) issue('控制台错误: ' + errors.join(' | '));
await browser.close();

// ---------- 站点截图联系表 ----------
for (let g = 0; g < 4; g++) {
  const comps = [];
  for (let k = 0; k < 6; k++) {
    const idx = g * 6 + k;
    const f = 'shots/station_' + String(idx).padStart(2, '0') + '.png';
    if (!fs.existsSync(f)) continue;
    const buf = await sharp(f).resize(720, 450).png().toBuffer();
    comps.push({ input: buf, left: (k % 2) * 720, top: Math.floor(k / 2) * 450 });
  }
  if (comps.length) await sharp({ create: { width: 1440, height: 1350, channels: 3, background: '#000' } }).composite(comps).jpeg({ quality: 84 }).toFile('shots/stations_' + g + '.jpg');
}
report.summary = { stations_ok: report.stations.filter((s) => s.ok).length + '/' + report.stations.length, geo_ok: report.geo.filter((g) => g.ok).length + '/' + report.geo.length, issues: report.issues.length };
fs.writeFileSync('shots/verify-report.json', JSON.stringify(report, null, 1));
console.log('SUMMARY', JSON.stringify(report.summary));
console.log('flicker', JSON.stringify(report.flicker));
console.log('interaction', JSON.stringify(report.interaction));
console.log('tour', JSON.stringify(report.tour));
console.log('embed', JSON.stringify(report.embed), 'mobile', JSON.stringify(report.mobile));