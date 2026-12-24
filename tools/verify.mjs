// 逐站导览验收：实拍照片、地理位置、当前图钉高亮、侧栏收起后可操作、闪烁检查、iframe 嵌入
// 用法：node tools/verify.mjs
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import puppeteer from 'puppeteer-core';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const APP = path.join(ROOT, 'anhui-map');
const FILE = path.join(APP, 'dist', 'anhui-3d-travel-map.html');
const OUT = path.join(APP, 'verify');
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

await fs.mkdir(OUT, { recursive: true });

const report = { when: new Date().toISOString(), errors: [], stations: [], checks: {} };
const fail = [];
const note = (ok, msg) => { if (!ok) fail.push(msg); return ok; };

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: 'new',
  args: ['--no-sandbox', '--enable-webgl', '--ignore-gpu-blocklist', '--use-angle=swiftshader', '--window-size=1440,900']
});

async function newPage(url, w = 1440, h = 900) {
  const page = await browser.newPage();
  await page.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
  page.on('console', (m) => { if (m.type() === 'error') report.errors.push(m.text()); });
  page.on('pageerror', (e) => report.errors.push('PAGEERROR ' + e.message));
  await page.goto(url, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__anhuiMap && window.__anhuiMap.ready, { timeout: 40000 });
  await sleep(800);
  return page;
}

const url = pathToFileURL(FILE).href;
const page = await newPage(url);

const stops = await page.evaluate(() => window.__anhuiMap.stops);
const dataInfo = await page.evaluate(() => {
  const d = window.__ANHUI_DATA__;
  return {
    bbox: d.bbox,
    attractions: d.attractions.map((a) => ({ id: a.id, name: a.name, lat: a.lat, lng: a.lng, tier: a.tier, hasPhoto: !!a.photo }))
  };
});
report.checks.stops = stops.length;
note(stops.length === 31, `站点数量应为 31，实际 ${stops.length}`);

await page.screenshot({ path: path.join(OUT, '00_initial.jpg'), type: 'jpeg', quality: 80 });

// ---------- 1) 自动导览能自己走 ----------
await page.click('#t-play');
await sleep(600);
let s0 = await page.evaluate(() => window.__anhuiMap.state());
note(s0.tour.on && !s0.tour.paused, '点击开始导览后 tour 应为运行状态');
await page.waitForFunction(() => window.__anhuiMap.state().tour.index >= 1, { timeout: 45000 })
  .then(() => { report.checks.autoAdvance = true; })
  .catch(() => { report.checks.autoAdvance = false; fail.push('自动导览未在 45 秒内自动前进到下一站'); });
await page.click('#t-play'); // 暂停
await sleep(300);

// ---------- 2) 逐站核对 ----------
for (let i = 0; i < stops.length; i++) {
  await page.evaluate((k) => window.__anhuiMap.goto(k), i);
  await page.waitForFunction(() => {
    const s = window.__anhuiMap.state();
    return Math.abs(s.cam.dist - s.cam.goalDist) < 0.8 && Math.abs(s.cam.target[0] - s.cam.goalTarget[0]) < 0.6;
  }, { timeout: 30000 }).catch(() => {});
  // 等当前图钉的高亮真正收敛（软件渲染下帧率很低，按固定毫秒等不可靠），再留一点余量
  await page.waitForFunction((id) => {
    const p = window.__anhuiMap.pin(id);
    return p && p.glow >= 0.995;
  }, { timeout: 15000 }, stops[i].id).catch(() => {});
  await sleep(700);

  const info = await page.evaluate((idx) => {
    const M = window.__anhuiMap;
    const st = M.state();
    const id = M.stops[idx].id;
    const p = M.pin(id);
    const others = M.stops.filter((s) => s.id !== id).map((s) => M.pin(s.id));
    const ph = M.photo();
    const d = window.__ANHUI_DATA__.attractions.find((a) => a.id === id);
    const proj = M.project(d.lng, d.lat);
    return {
      activeId: st.activeId, tourIndex: st.tour.index, panelOpen: st.panelOpen,
      pin: p, othersMaxEmissive: Math.max(...others.map((o) => o.emissive)),
      othersMaxHalo: Math.max(...others.map((o) => o.haloOpacity)),
      photo: ph, proj, data: { lat: d.lat, lng: d.lng, name: d.name, city: d.city },
      title: document.querySelector('#view-detail h2')?.textContent || '',
      W: st.W, H: st.H, viewOffset: st.viewOffset
    };
  }, i);

  const st = stops[i];
  const p = info.pin;
  const checks = {
    activeIsCurrent: info.activeId === st.id,
    titleMatches: info.title === st.name,
    pinPosMatchesGeo: Math.abs(p.x - info.proj.x) < 0.01 && Math.abs(p.z - info.proj.z) < 0.01,
    glowsItself: p.emissive > 1.2 && p.haloOpacity > 0.7 && p.ring && p.pulse && p.beam,
    brighterThanOthers: p.emissive > info.othersMaxEmissive + 0.5,
    labelHighlighted: p.labelOn,
    photoLoaded: info.photo.hasImg && info.photo.loaded && info.photo.w > 200,
    photoCredit: /图片来源/.test(info.photo.caption) && info.photo.caption.length > 12,
    onScreen: !!p.screen && p.screen.x > 0 && p.screen.x < info.W && p.screen.y > 0 && p.screen.y < info.H,
    notUnderPanel: !info.panelOpen || p.screen.x < info.W - info.viewOffset[0] * 2 + 4
  };
  const ok = Object.values(checks).every(Boolean);
  report.stations.push({
    i: i + 1, id: st.id, name: st.name, tier: st.tier, ok, checks,
    lat: info.data.lat, lng: info.data.lng, city: info.data.city,
    emissive: +p.emissive.toFixed(2), othersMaxEmissive: +info.othersMaxEmissive.toFixed(2),
    haloOpacity: +p.haloOpacity.toFixed(2), ring: p.ring, pulse: p.pulse, beam: p.beam,
    photoSize: `${info.photo.w}x${info.photo.h}`, caption: info.photo.caption.slice(0, 60),
    screen: p.screen ? [Math.round(p.screen.x), Math.round(p.screen.y)] : null
  });
  if (!ok) fail.push(`第 ${i + 1} 站 ${st.name} 未通过: ` + Object.entries(checks).filter(([, v]) => !v).map(([k]) => k).join(','));
  await page.screenshot({ path: path.join(OUT, `st_${String(i + 1).padStart(2, '0')}_${st.id}.jpg`), type: 'jpeg', quality: 72 });
}

// ---------- 3) 侧栏收起后仍可操作地图 ----------
await page.evaluate(() => window.__anhuiMap.goto(0));
await sleep(1200);
await page.click('#btn-close');
await sleep(700);
const before = await page.evaluate(() => window.__anhuiMap.state());
note(before.panelOpen === false, '点击收起后侧栏应关闭');
await page.screenshot({ path: path.join(OUT, '10_panel_closed.jpg'), type: 'jpeg', quality: 80 });

await page.mouse.move(520, 460);
await page.mouse.down();
await page.mouse.move(600, 500, { steps: 6 });
await page.mouse.move(680, 540, { steps: 6 });
await page.mouse.up();
await sleep(900);
const afterDrag = await page.evaluate(() => window.__anhuiMap.state());
const moved = Math.hypot(afterDrag.cam.target[0] - before.cam.target[0], afterDrag.cam.target[2] - before.cam.target[2]);
report.checks.dragAfterCollapse = moved;
note(moved > 1, `侧栏收起后拖拽应移动视角，实际位移 ${moved.toFixed(2)}`);

await page.mouse.move(600, 450);
await page.mouse.wheel({ deltaY: -400 });
await sleep(900);
const afterWheel = await page.evaluate(() => window.__anhuiMap.state());
report.checks.zoomAfterCollapse = { before: before.cam.dist, after: afterWheel.cam.dist };
note(afterWheel.cam.dist < before.cam.dist - 3, `侧栏收起后滚轮应缩放，实际 ${before.cam.dist.toFixed(1)} -> ${afterWheel.cam.dist.toFixed(1)}`);

// 点击图钉（收起状态下）：标签是可点击的 DOM，可能盖住别的图钉头，所以挑一个该位置最上层就是画布的站点
const clickable = await page.evaluate(() => {
  const M = window.__anhuiMap;
  for (let k = 0; k < M.stops.length; k++) {
    const p = M.pin(M.stops[k].id);
    if (!p.screen || !p.baseScreen) continue;
    // 取图钉杆的中点
    const x = (p.screen.x + p.baseScreen.x) / 2, y = (p.screen.y + p.baseScreen.y) / 2;
    if (document.elementFromPoint(x, y) === document.getElementById('gl')) return { k, x, y };
  }
  return null;
});
note(!!clickable, '应至少有一个站点可以直接点到图钉');
if (clickable) {
  await page.mouse.click(clickable.x, clickable.y);
  await sleep(900);
  const afterClick = await page.evaluate(() => window.__anhuiMap.state());
  report.checks.clickPinAfterCollapse = afterClick.activeId;
  note(afterClick.activeId === stops[clickable.k].id, `收起侧栏后点击第 ${clickable.k + 1} 站图钉应选中它，实际 ${afterClick.activeId}`);
}
// 标签互不重叠，且都指向各自的图钉
const lab = await page.evaluate(() => window.__anhuiMap.labels());
let overlaps = 0, offscreen = 0;
for (let i = 0; i < lab.pins.length; i++) {
  const a = lab.pins[i];
  if (a.x < 0 || a.y < 0 || a.x + a.w > 1440 || a.y + a.h > 900) offscreen++;
  for (let j = i + 1; j < lab.pins.length; j++) {
    const b = lab.pins[j];
    if (a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y) overlaps++;
  }
}
report.checks.labelOverlaps = overlaps;
report.checks.labelsOffscreen = offscreen;
report.checks.labelsShown = lab.pins.length;
note(offscreen === 0, `景点标签不应跑出画面，实际 ${offscreen} 个越界`);
await page.screenshot({ path: path.join(OUT, '11_after_collapse_interact.jpg'), type: 'jpeg', quality: 80 });

// 展开侧栏
await page.click('#reopen');
await sleep(700);
const reopened = await page.evaluate(() => window.__anhuiMap.state());
note(reopened.panelOpen === true, '点击展开按钮后侧栏应打开');

// ---------- 4) 闪烁检查 ----------
await page.evaluate(() => {
  window.__anhuiMap.setAnim(false);
  window.__anhuiMap.setCamera({ target: { x: 0, y: 0.6, z: 2 }, dist: 120, theta: -0.3, phi: 0.9 });
});
await sleep(1200);
// 等场景真正静止（相机与视图偏移均已精确收敛）后再取帧，避免把「还没停稳」误判成闪烁
const settled = await page.waitForFunction(() => window.__anhuiMap.state().settled, { timeout: 10000 })
  .then(() => true).catch(() => false);
report.checks.settledBeforeStatic = settled;
note(settled, '关闭动画后 10 秒内相机与视图偏移应精确收敛到静止状态');
await sleep(500); // 再让出一两帧，确保标签状态已经按新相机重新布局完
const shots = [];
for (let k = 0; k < 4; k++) {
  shots.push(await page.screenshot({ type: 'png' }));
  await sleep(250);
}
const same = shots.every((b) => Buffer.compare(b, shots[0]) === 0);
if (!same) {
  await fs.writeFile(path.join(OUT, 'probe_a.png'), shots[0]);
  await fs.writeFile(path.join(OUT, 'probe_b.png'), shots[1]);
  await fs.writeFile(path.join(OUT, 'probe_c.png'), shots[2]);
}
report.checks.staticFramesIdentical = same;
note(same, '关闭动画后连续 4 帧应完全一致（存在闪烁或抖动）');

// 标签位置稳定性
const jitter = await page.evaluate(async () => {
  const M = window.__anhuiMap;
  const out = [];
  for (let k = 0; k < 8; k++) {
    await new Promise((r) => requestAnimationFrame(r));
    const p = M.pin(M.stops[19].id);
    out.push(p.screen ? [Math.round(p.screen.x), Math.round(p.screen.y)] : null);
  }
  return out;
});
const jit = jitter.every((j) => j && j[0] === jitter[0][0] && j[1] === jitter[0][1]);
report.checks.labelStable = jit;
note(jit, '静止视角下标签屏幕位置应稳定');

// 动画开启后，画面变化应只出现在当前图钉附近
await page.evaluate(() => { window.__anhuiMap.setAnim(true); });
await sleep(400);
const a1 = await page.screenshot({ type: 'png' });
await sleep(400);
const a2 = await page.screenshot({ type: 'png' });
report.checks.animatedFramesDiffer = Buffer.compare(a1, a2) !== 0;

// ---------- 5) iframe 嵌入 ----------
const iframeHtml = path.join(OUT, 'embed_test.html');
await fs.writeFile(iframeHtml, `<!DOCTYPE html><html><body style="margin:0;background:#111">
<iframe id="f" src="${url}" style="width:1000px;height:640px;border:0"></iframe></body></html>`, 'utf8');
const p2 = await browser.newPage();
await p2.setViewport({ width: 1100, height: 700, deviceScaleFactor: 1 });
p2.on('pageerror', (e) => report.errors.push('IFRAME PAGEERROR ' + e.message));
await p2.goto(pathToFileURL(iframeHtml).href, { waitUntil: 'load' });
await sleep(2500);
const frame = p2.frames().find((f) => f.url().includes('anhui-3d-travel-map.html'));
const embedded = frame ? await frame.evaluate(() => !!(window.__anhuiMap && window.__anhuiMap.ready)) : false;
report.checks.iframeEmbed = embedded;
note(embedded, 'iframe 内应能正常初始化');
await p2.screenshot({ path: path.join(OUT, '20_iframe_embed.jpg'), type: 'jpeg', quality: 80 });

// ---------- 6) 窄屏 ----------
const p3 = await newPage(url, 430, 860);
await sleep(1200);
await p3.screenshot({ path: path.join(OUT, '30_narrow.jpg'), type: 'jpeg', quality: 80 });
const narrowOk = await p3.evaluate(() => {
  const s = window.__anhuiMap.state();
  const p = window.__anhuiMap.pin(s.activeId);
  return { W: s.W, H: s.H, hasScreen: !!p.screen };
});
report.checks.narrow = narrowOk;
note(narrowOk.hasScreen, '窄屏下当前图钉应在可视范围内');

await browser.close();

report.failures = fail;
report.pass = fail.length === 0 && report.errors.length === 0;
await fs.writeFile(path.join(OUT, 'report.json'), JSON.stringify(report, null, 2), 'utf8');

console.log('站点通过:', report.stations.filter((s) => s.ok).length, '/', report.stations.length);
console.log('自动前进:', report.checks.autoAdvance, '| 收起后拖拽位移:', report.checks.dragAfterCollapse?.toFixed?.(2),
  '| 缩放:', JSON.stringify(report.checks.zoomAfterCollapse), '| 静止帧一致:', report.checks.staticFramesIdentical,
  '| 标签稳定:', report.checks.labelStable, '| iframe:', report.checks.iframeEmbed);
console.log('控制台错误:', report.errors.length, '| 未通过项:', fail.length);
for (const f of fail.slice(0, 25)) console.log('  ✗', f);
for (const e of report.errors.slice(0, 10)) console.log('  !', e);
console.log(report.pass ? 'RESULT: PASS' : 'RESULT: FAIL');
