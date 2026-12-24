// 北京独立验收脚本：真实 Chrome 打开最终单文件 HTML，绑定 SHA-256，所有交互为真实鼠标/触控/子框架点击
import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
import fsSync from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';
import sharp from 'sharp';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const target = path.join(root, 'dist', 'beijing-3d-travel-map.html');
const url = pathToFileURL(target).href;
const out = path.join(root, 'verify');
const history = path.join(out, 'failed-history');
await fs.mkdir(out, { recursive: true });
await fs.mkdir(history, { recursive: true });
const sha256 = (file) => crypto.createHash('sha256').update(fsSync.readFileSync(file)).digest('hex');
const targetSha256 = sha256(target);
const targetBytes = (await fs.stat(target)).size;
const report = {
  province: 'beijing', target, targetSha256, targetBytes, date: new Date().toISOString(),
  stations: [], checks: {}, errors: [], consoleErrors: [], denied: [], externalRequests: [], issues: [], screenshots: []
};
const fail = (message) => { report.issues.push(message); console.error('ISSUE', message); };
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const wait = (page, fn, arg = null, timeout = 90000) => page.waitForFunction(fn, { timeout, polling: 200 }, arg);
const save = async () => {
  report.finalSha256 = sha256(target);
  report.finalBytes = fsSync.statSync(target).size;
  report.sha256Matches = report.finalSha256 === targetSha256 && report.targetSha256 === targetSha256 && report.finalBytes === targetBytes;
  const summary = {
    pass: !!report.pass, province: 'beijing', target: report.target, targetSha256: report.targetSha256, finalSha256: report.finalSha256,
    sha256Matches: report.sha256Matches, bytes: report.targetBytes, stationCount: report.stations.length,
    passedStations: report.stations.filter((s) => s.passed).length, checks: report.checks,
    issues: report.issues, errors: report.errors, consoleErrors: report.consoleErrors, denied: report.denied, externalRequests: report.externalRequests,
    date: report.date
  };
  await fs.writeFile(path.join(out, 'report.json'), JSON.stringify(report, null, 2));
  await fs.writeFile(path.join(out, 'verification-summary.json'), JSON.stringify(summary, null, 2));
  if (!report.pass) {
    const stamp = new Date().toISOString().replace(/[:.]/g, '-');
    const base = 'failed-' + stamp + '-' + targetSha256.slice(0, 8);
    await fs.writeFile(path.join(history, base + '-report.json'), JSON.stringify(report, null, 2));
    await fs.writeFile(path.join(history, base + '-summary.json'), JSON.stringify(summary, null, 2));
  }
};
function attach(page, name) {
  page.on('pageerror', (e) => { const m = name + ' pageerror: ' + e.message; report.errors.push(m); });
  page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(name + ' console: ' + m.text()); });
  page.on('request', (req) => { if (/^https?:\/\//i.test(req.url())) report.externalRequests.push({ page: name, url: req.url() }); });
}
async function setup(page, name) {
  page.setDefaultTimeout(90000);
  await page.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  attach(page, name);
  await page.setRequestInterception(true);
  page.on('request', (req) => {
    if (/^https?:\/\//i.test(req.url())) { report.denied.push({ page: name, url: req.url() }); req.abort(); }
    else req.continue();
  });
}
let browser;
try {
  console.log('打开最终离线文件', target, targetBytes, targetSha256);
  browser = await puppeteer.launch({
    executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, timeout: 90000,
    args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--window-size=1080,760']
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await setup(page, 'desktop');
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await wait(page, () => window.__beijingMap && window.__beijingMap.ready === true, null, 120000);
  await wait(page, () => { const i = document.querySelector('#ph-img'); return !!(i && i.complete && i.naturalWidth >= 400); }, null, 60000);
  report.checks.gpu = await page.evaluate(() => window.__beijingMap.gpu);

  // ---------- 数据与离线内联检查
  const audit = await page.evaluate(() => {
    const D = window.__BEIJING_DATA__, M = window.__beijingMap;
    return {
      runtimeReady: !!M && M.ready === true, stops: M.stops.length, order: D.order.slice(),
      ids: D.attractions.map((a) => a.id),
      offlinePhotos: D.attractions.every((a) => typeof a.photo.src === 'string' && a.photo.src.startsWith('data:image/jpeg;base64,') && a.photo.src.length > 5000),
      offlineAssets: {
        terrain: typeof D.assets.terrain === 'string' && D.assets.terrain.startsWith('data:image/jpeg;base64,'),
        normal: typeof D.assets.normal === 'string' && D.assets.normal.startsWith('data:image/jpeg;base64,'),
        mask: typeof D.assets.mask === 'string' && D.assets.mask.startsWith('data:image/png;base64,')
      },
      grid: { nx: D.grid.nx, ny: D.grid.ny, hmax: D.grid.hmax, heightsLen: typeof D.grid.heights === 'string' ? D.grid.heights.length : 0 },
      geo: { cities: D.cities.length, peaks: D.peaks.length, lakes: D.lakes.length, rivers: D.rivers.length, riverLabels: (D.riverLabels || []).length, provinceRings: D.province.length, prefectures: D.prefectures.length },
      items: D.attractions.map((a) => ({
        id: a.id, name: a.name, tier: a.tier, lat: a.lat, lng: a.lng, summary: a.summary,
        highlights: a.highlights.length, tips: a.tips.length,
        practical: Object.keys(a.practical || {}), practicalAllNonEmpty: ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'].every((k) => typeof a.practical?.[k] === 'string' && a.practical[k].trim().length > 3),
        photo: { artist: a.photo.artist, license: a.photo.license, page: a.photo.page, note: a.photo.note, licenseStatus: a.photo.licenseStatus, visualChecked: a.photo.visualChecked },
        coordSource: a.coordSource, coordNotes: a.coordNotes, sources: a.sources
      }))
    };
  });
  const expectedPractical = ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'];
  const order = audit.order;
  const dataChecks = {
    runtimeReady: audit.runtimeReady,
    stationCount20: audit.stops === 20 && audit.ids.length === 20 && new Set(audit.ids).size === 20,
    orderComplete: order.length === 20 && new Set(order).size === 20 && order.every((id) => audit.ids.includes(id)),
    offlinePhotos: audit.offlinePhotos,
    offlineAssets: Object.values(audit.offlineAssets).every(Boolean),
    realGrid: audit.grid.nx > 400 && audit.grid.ny > 300 && audit.grid.hmax > 2000 && audit.grid.heightsLen > 100000,
    geoLayers: audit.geo.cities > 10 && audit.geo.peaks > 20 && audit.geo.lakes >= 5 && audit.geo.rivers > 50 && audit.geo.prefectures === 16 && audit.geo.provinceRings >= 1,
    contentAll: audit.items.every((a) => a.highlights >= 5 && a.tips >= 3 && expectedPractical.every((k) => a.practical.includes(k)) && a.practicalAllNonEmpty && a.summary.trim().length > 20 && a.coordNotes && a.coordNotes.includes('非米级导航') && a.sources.length >= 1),
    photoMetaAll: audit.items.every((a) => a.photo.artist && a.photo.license && a.photo.page && a.photo.page.startsWith('https://') && a.photo.visualChecked === true && a.photo.note && (a.photo.licenseStatus === 'open' || (a.photo.licenseStatus === 'unconfirmed' && a.photo.note.includes('未确认开放许可'))))
  };
  report.checks.dataAudit = { dataChecks, geo: audit.geo, grid: audit.grid, offlineAssets: audit.offlineAssets };
  for (const [k, v] of Object.entries(dataChecks)) if (!v) fail('数据审计失败：' + k);
  report.data = audit.items;

  // ---------- 等级渲染
  const tierRendering = await page.evaluate(() => window.__beijingMap.stops.map((s) => {
    const pin = window.__beijingMap.pin(s.id), tier = window.__BEIJING_DATA__.tiers[s.tier];
    return { id: s.id, tier: s.tier, color: pin.ringColor.toLowerCase(), expectedColor: tier.color.toLowerCase(), height: pin.height, radius: pin.radius };
  }));
  const tierHeights = { S: 6.6, A: 4.7, B: 3.3 };
  report.checks.tierRendering = tierRendering.every((x) => x.color === x.expectedColor && x.height === tierHeights[x.tier] && x.height > 0);
  if (!report.checks.tierRendering) fail('图钉颜色或高度与等级配置不一致');
  await page.screenshot({ path: path.join(out, 'overview.png') });
  report.screenshots.push('overview.png');

  // ---------- 导览推进 / 暂停
  console.log('检查自动导览推进与暂停');
  await page.click('#t-play');
  await wait(page, () => window.__beijingMap.state().tour.index >= 1, null, 90000);
  const progressed = await page.evaluate(() => window.__beijingMap.state().tour);
  await page.click('#t-play');
  const pauseBefore = await page.evaluate(() => window.__beijingMap.state().tour);
  await pause(1000);
  const pauseAfter = await page.evaluate(() => window.__beijingMap.state().tour);
  const pauseStable = pauseAfter.paused === true && pauseBefore.paused === true && pauseAfter.t === pauseBefore.t && pauseAfter.index === pauseBefore.index && pauseAfter.phase === pauseBefore.phase && pauseAfter.on === true;
  report.checks.autoProgress = { progressed, advanced: progressed.index >= 1 && progressed.on === true };
  report.checks.pause = { before: pauseBefore, after: pauseAfter, stable: pauseStable };
  if (!report.checks.autoProgress.advanced) fail('自动导览未推进到下一站');
  if (!pauseStable) fail('暂停后导览计时/站点未冻结');

  // ---------- 末站停止且不回首
  console.log('检查末站导览停止且不回首站');
  await page.click('#btn-reset');
  await wait(page, () => window.__beijingMap.state().tour.on === false, null, 30000);
  const lastId = order[order.length - 1];
  await page.click('#panel [data-tab="list"]');
  await page.click('#view-list .item[data-id="' + lastId + '"]');
  await wait(page, ({ id }) => window.__beijingMap.state().activeId === id && window.__beijingMap.state().tour.index === 19, { id: lastId }, 30000);
  await page.click('#t-play');
  await wait(page, () => { const st = window.__beijingMap.state().tour; return st.phase === 'done' && st.on === false; }, null, 120000);
  const tourEnd = await page.evaluate(() => window.__beijingMap.state().tour);
  await pause(3000);
  const tourEndLater = await page.evaluate(() => window.__beijingMap.state().tour);
  const endOk = tourEnd.on === false && tourEnd.paused === false && tourEnd.index === 19 && tourEnd.phase === 'done' && tourEndLater.on === false && tourEndLater.index === 19 && tourEndLater.phase === 'done';
  report.checks.tourEnd = { atDone: tourEnd, after3s: tourEndLater, stoppedAtLastNoLoop: endOk };
  if (!endOk) fail('末站导览结束后未保持停止或回首站');

  // ---------- 20 站真实列表点击、标题、照片、作者/来源/许可、内容
  console.log('逐站真实列表点击验收', order.length, '站');
  for (let i = 0; i < order.length; i++) {
    const id = order[i];
    await page.click('#panel [data-tab="list"]');
    await page.click('#view-list .item[data-id="' + id + '"]');
    await wait(page, ({ id }) => {
      const M = window.__beijingMap; const s = M.stops.find((x) => x.id === id);
      return M.state().activeId === id && M.pin(id) && M.pin(id).glow > 0.995 && document.querySelector('#view-detail h2')?.textContent === s.name;
    }, { id }, 30000);
    await wait(page, () => { const im = document.querySelector('#ph-img'); return !!(im && im.complete && im.naturalWidth >= 400); }, null, 30000);
    await page.waitForFunction(() => window.__beijingMap.state().cam.settled, { timeout: 20000 }).catch(() => {});
    const row = await page.evaluate(({ id }) => {
      const M = window.__beijingMap, D = window.__BEIJING_DATA__;
      const a = D.attractions.find((x) => x.id === id), exp = M.stops.find((x) => x.id === id), pin = M.pin(id), xy = M.project(a.lng, a.lat);
      const img = document.querySelector('#ph-img'), cap = document.querySelector('#view-detail figcaption'), capLink = cap ? cap.querySelector('a') : null;
      const dts = [...document.querySelectorAll('#view-detail .prac dt')].map((e) => e.textContent.trim());
      const dds = [...document.querySelectorAll('#view-detail .prac dd')].map((e) => e.textContent.trim());
      const hl = [...document.querySelectorAll('#view-detail .sec:not(.tips) li')].map((e) => e.textContent.trim());
      const tips = [...document.querySelectorAll('#view-detail .sec.tips li')].map((e) => e.textContent.trim());
      const srcs = [...document.querySelectorAll('#view-detail .srcs a')].map((e) => e.getAttribute('href') || '');
      return {
        id, expectedName: exp.name, title: document.querySelector('#view-detail h2')?.textContent || '', active: M.state().activeId,
        pin: { x: pin.x, z: pin.z, glow: pin.glow, color: pin.ringColor, labelOn: pin.labelOn, labelShown: pin.labelShown, act: pin.act },
        xy, lat: a.lat, lng: a.lng,
        loc: document.querySelector('#view-detail .loc')?.textContent || '',
        image: { loaded: !!(img && img.complete && img.naturalWidth > 0), w: img ? img.naturalWidth : 0, h: img ? img.naturalHeight : 0, isData: !!img && (img.src || '').startsWith('data:image/jpeg;base64,'), srcLen: img ? (img.src || '').length : 0 },
        caption: cap ? cap.textContent.trim() : '', captionHref: capLink ? capLink.getAttribute('href') || '' : '',
        photo: { page: a.photo.page, artist: a.photo.artist, license: a.photo.license, licenseStatus: a.photo.licenseStatus, note: a.photo.note },
        counts: { highlights: hl.length, tips: tips.length, emptyHighlights: hl.filter((x) => !x).length, emptyTips: tips.filter((x) => !x).length },
        practical: { labels: dts, values: dds, allFilled: dts.length === 6 && dds.length === 6 && dds.every((x) => x.length > 2) },
        sources: srcs, coordSource: a.coordSource, summary: a.summary
      };
    }, { id });
    const expectedLoc = row.lat.toFixed(4) + '°N, ' + row.lng.toFixed(4) + '°E';
    const checks = {
      title: row.title === row.expectedName && row.title.length > 0,
      active: row.active === id,
      pinPosition: Math.hypot(row.pin.x - row.xy.x, row.pin.z - row.xy.z) < 0.001 && row.pin.glow > 0.995 && row.pin.labelOn === true,
      photoLoaded: row.image.loaded && row.image.w >= 400 && row.image.h >= 300 && row.image.isData,
      attribution: row.caption.includes(row.photo.artist) && row.caption.includes(row.photo.license) && row.caption.includes('图片来源') && row.caption.includes('授权：') && row.captionHref === row.photo.page && row.caption.includes(row.photo.note),
      licenseWarningRule: row.photo.licenseStatus === 'open' || (row.photo.licenseStatus === 'unconfirmed' && row.caption.includes('未确认开放许可')),
      location: row.loc.includes(expectedLoc),
      content: row.counts.highlights >= 5 && row.counts.tips >= 3 && row.counts.emptyHighlights === 0 && row.counts.emptyTips === 0 && row.summary.trim().length > 20,
      practical: row.practical.allFilled && ['门票', '预约/购票', '开放时间', '最佳季节', '交通', '建议时长'].every((x) => row.practical.labels.includes(x)),
      sources: row.sources.length >= 1 && row.sources.every((u) => /^https?:\/\//.test(u)) && /^https?:\/\//.test(row.coordSource)
    };
    const passed = Object.values(checks).every(Boolean);
    report.stations.push({ ...row, checks, passed });
    if (!passed) fail(id + ' 站点检查失败：' + Object.entries(checks).filter(([, v]) => !v).map(([k]) => k).join(','));
    const shot = 'station-' + String(i + 1).padStart(2, '0') + '-' + id + '.jpg';
    await page.screenshot({ path: path.join(out, shot), type: 'jpeg', quality: 82 });
    report.screenshots.push(shot);
    if ((i + 1) % 5 === 0) console.log('  已完成', i + 1, '/', order.length);
  }

  // ---------- 收起侧栏
  console.log('检查收起侧栏、冻结画面与真实鼠标控制');
  await page.click('#btn-close');
  await wait(page, () => window.__beijingMap.state().panelOpen === false, null, 30000);
  await page.evaluate(() => window.__beijingMap.setAnim(false));
  await page.evaluate(() => { window.__beijingMap.setCamera({ target: { x: 0, y: 0.6, z: 2 }, dist: 78, theta: -0.3, phi: 0.92 }); });
  await wait(page, () => window.__beijingMap.state().settled === true, null, 60000);
  await pause(900);
  const shotA = await page.screenshot({ type: 'png' });
  await pause(500);
  const shotB = await page.screenshot({ type: 'png' });
  const aRaw = await sharp(shotA).raw().toBuffer({ resolveWithObject: true });
  const bRaw = await sharp(shotB).raw().toBuffer({ resolveWithObject: true });
  let changedPixels = 0, maxChannelSumDelta = 0;
  if (aRaw.info.width !== bRaw.info.width || aRaw.info.height !== bRaw.info.height) fail('冻结画面两次截图尺寸不同');
  else {
    const ch = aRaw.info.channels;
    for (let k = 0; k < aRaw.data.length; k += ch) {
      const d = Math.abs(aRaw.data[k] - bRaw.data[k]) + Math.abs(aRaw.data[k + 1] - bRaw.data[k + 1]) + Math.abs(aRaw.data[k + 2] - bRaw.data[k + 2]);
      if (d > 30) changedPixels++;
      if (d > maxChannelSumDelta) maxChannelSumDelta = d;
    }
  }
  report.checks.frozenFrame = { changedPixels, thresholdSumDelta: 30, maxChannelSumDelta, width: aRaw.info.width, height: aRaw.info.height, pass: changedPixels === 0 };
  if (changedPixels !== 0) fail('冻结画面有 ' + changedPixels + ' 个明显变化像素');
  await fs.writeFile(path.join(out, 'frozen-frame-a.png'), shotA);

  // 真实鼠标平移
  const panBase = await page.evaluate(() => window.__beijingMap.state());
  await page.mouse.move(520, 380);
  await page.mouse.down();
  await page.mouse.move(690, 440, { steps: 12 });
  await page.mouse.up();
  await wait(page, ({ x, z }) => { const st = window.__beijingMap.state(); return st.settled && Math.hypot(st.cam.target[0] - x, st.cam.target[2] - z) > 0.8; }, { x: panBase.cam.target[0], z: panBase.cam.target[2] }, 30000);
  const afterPan = await page.evaluate(() => window.__beijingMap.state());
  const panDist = Math.hypot(afterPan.cam.target[0] - panBase.cam.target[0], afterPan.cam.target[2] - panBase.cam.target[2]);
  // 真实滚轮缩放
  await page.mouse.move(540, 380);
  await page.mouse.wheel({ deltaY: -380 });
  await wait(page, ({ d }) => { const st = window.__beijingMap.state(); return st.settled && st.cam.dist < d - 0.5; }, { d: afterPan.cam.dist }, 30000);
  const afterZoom = await page.evaluate(() => window.__beijingMap.state());
  const zoomRatio = afterZoom.cam.dist / afterPan.cam.dist;
  // 真实右键旋转
  await page.mouse.move(540, 380);
  await page.mouse.down({ button: 'right' });
  await page.mouse.move(670, 430, { steps: 12 });
  await page.mouse.up({ button: 'right' });
  await wait(page, ({ th, ph }) => { const st = window.__beijingMap.state(); return st.settled && (Math.abs(st.cam.theta - th) > 0.1 || Math.abs(st.cam.phi - ph) > 0.05); }, { th: afterZoom.cam.theta, ph: afterZoom.cam.phi }, 30000);
  const afterRotate = await page.evaluate(() => window.__beijingMap.state());
  const thetaDelta = Math.abs(afterRotate.cam.theta - afterZoom.cam.theta);
  const phiDelta = Math.abs(afterRotate.cam.phi - afterZoom.cam.phi);
  const collapsedOk = panBase.panelOpen === false && panDist > 0.8 && afterPan.panelOpen === false && zoomRatio < 0.98 && afterZoom.panelOpen === false && (thetaDelta > 0.1 || phiDelta > 0.05) && afterRotate.panelOpen === false;
  report.checks.collapsedControls = {
    panelOpen: panBase.panelOpen,
    pan: { beforeTarget: panBase.cam.target, afterTarget: afterPan.cam.target, delta: +panDist.toFixed(3), pass: panDist > 0.8 },
    zoom: { beforeDist: afterPan.cam.dist, afterDist: afterZoom.cam.dist, ratio: +zoomRatio.toFixed(3), pass: zoomRatio < 0.98 },
    rotate: { beforeTheta: afterZoom.cam.theta, afterTheta: afterRotate.cam.theta, beforePhi: afterZoom.cam.phi, afterPhi: afterRotate.cam.phi, thetaDelta: +thetaDelta.toFixed(3), phiDelta: +phiDelta.toFixed(3), pass: thetaDelta > 0.1 || phiDelta > 0.05 },
    pass: collapsedOk
  };
  if (!collapsedOk) fail('侧栏收起后真实平移/缩放/旋转失败');

  // ---------- 真实可见针柱鼠标点击拾取
  await page.click('#btn-reset');
  await wait(page, () => { const st = window.__beijingMap.state(); return st.tour.on === false && st.settled === true; }, null, 60000);
  const candidates = await page.evaluate(() => {
    const M = window.__beijingMap, canvas = document.getElementById('gl'), W = innerWidth, H = innerHeight, active = M.state().activeId;
    const pins = M.stops.map((s) => ({ id: s.id, p: M.pin(s.id) }));
    return pins.filter(({ id, p }) => id !== active && p.screen && p.baseScreen).map(({ id, p }) => {
      const head = { x: p.screen.x, y: p.screen.y };
      const stem = { x: p.screen.x + (p.baseScreen.x - p.screen.x) * 0.42, y: p.screen.y + (p.baseScreen.y - p.screen.y) * 0.42 };
      const okStem = stem.x > 10 && stem.x < W - 10 && stem.y > 10 && stem.y < H - 80 && document.elementFromPoint(stem.x, stem.y) === canvas;
      const okHead = head.x > 10 && head.x < W - 10 && head.y > 10 && head.y < H - 80 && document.elementFromPoint(head.x, head.y) === canvas;
      const others = pins.filter((o) => o.id !== id && o.p.screen).map((o) => Math.hypot(o.p.screen.x - head.x, o.p.screen.y - head.y));
      return { id, head, stem, okStem, okHead, minOther: others.length ? Math.min(...others) : 999 };
    }).filter((c) => (c.okStem || c.okHead)).sort((a, b) => (b.okStem - a.okStem) || (b.minOther - a.minOther));
  });
  let pinClick = null;
  for (const c of candidates) {
    if (c.minOther < 30) continue;
    const pt = c.okStem ? c.stem : c.head;
    const before = await page.evaluate(() => window.__beijingMap.state().activeId);
    await page.mouse.move(pt.x, pt.y);
    await pause(140);
    await page.mouse.down();
    await pause(60);
    await page.mouse.up();
    await pause(1100);
    const after = await page.evaluate(() => window.__beijingMap.state().activeId);
    pinClick = { targetId: c.id, part: c.okStem ? 'stem' : 'head', point: { x: +pt.x.toFixed(1), y: +pt.y.toFixed(1) }, activeBefore: before, activeAfter: after, minOtherPinPx: +c.minOther.toFixed(1), hit: after === c.id };
    if (pinClick.hit) break;
    await page.click('#btn-reset');
    await wait(page, () => window.__beijingMap.state().settled === true, null, 30000).catch(() => {});
  }
  report.checks.pinClick = pinClick || { hit: false, reason: 'no visible unobstructed pin candidate' };
  report.checks.pinClick.candidatesAvailable = candidates.length;
  if (!pinClick || !pinClick.hit) fail('真实鼠标点击可见针柱未命中目标站点');
  await page.screenshot({ path: path.join(out, 'collapsed.png') });
  report.screenshots.push('collapsed.png');
  await page.close();

  // ---------- iframe 真实子框架交互
  console.log('检查 iframe 真实子框架点击');
  const iframePath = path.join(out, 'iframe-test.html');
  await fs.writeFile(iframePath, '<!doctype html><meta charset="utf-8"><title>iframe test</title><body style="margin:0;overflow:hidden"><iframe id="f" src="' + url + '" style="border:0;width:100%;height:760px"></iframe></body>');
  const framePage = await browser.newPage();
  await framePage.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await setup(framePage, 'iframe');
  await framePage.goto(pathToFileURL(iframePath).href, { waitUntil: 'domcontentloaded', timeout: 120000 });
  const child = await framePage.waitForFrame((f) => f.url().replace(/%20/g, ' ').endsWith('beijing-3d-travel-map.html'), { timeout: 120000 });
  await child.waitForFunction(() => window.__beijingMap && window.__beijingMap.ready === true, { timeout: 120000 });
  await child.waitForFunction(() => { const im = document.querySelector('#ph-img'); return !!(im && im.complete && im.naturalWidth >= 400); }, { timeout: 60000 });
  const iframeTarget = order[3], iframeNext = order[4];
  await child.click('#panel [data-tab="list"]');
  await child.click('#view-list .item[data-id="' + iframeTarget + '"]');
  await child.waitForFunction(({ id }) => window.__beijingMap.state().activeId === id && window.__beijingMap.pin(id)?.glow > 0.995, { timeout: 30000 }, { id: iframeTarget });
  await child.waitForFunction(() => { const im = document.querySelector('#ph-img'); return !!(im && im.complete && im.naturalWidth >= 400); }, { timeout: 30000 });
  const iframeAfterList = await child.evaluate(({ expected }) => ({
    ready: !!window.__beijingMap && window.__beijingMap.ready === true, active: window.__beijingMap.state().activeId, expected,
    canvasWidth: document.getElementById('gl').clientWidth, photo: document.querySelector('#ph-img')?.naturalWidth || 0,
    caption: document.querySelector('#view-detail figcaption')?.textContent || ''
  }), { expected: iframeTarget });
  await child.click('#t-next');
  await child.waitForFunction(({ id }) => window.__beijingMap.state().activeId === id && window.__beijingMap.pin(id)?.glow > 0.995, { timeout: 30000 }, { id: iframeNext });
  await child.waitForFunction(() => { const im = document.querySelector('#ph-img'); return !!(im && im.complete && im.naturalWidth >= 400); }, { timeout: 30000 });
  const iframeAfterNext = await child.evaluate(() => ({ active: window.__beijingMap.state().activeId, photo: document.querySelector('#ph-img')?.naturalWidth || 0, title: document.querySelector('#view-detail h2')?.textContent || '' }));
  const iframeOk = iframeAfterList.ready && iframeAfterList.active === iframeTarget && iframeAfterList.canvasWidth >= 800 && iframeAfterList.photo >= 400 && iframeAfterNext.active === iframeNext && iframeAfterNext.photo >= 400;
  report.checks.iframe = { pass: iframeOk, afterListClick: iframeAfterList, afterNextClick: iframeAfterNext, childFrames: framePage.frames().length - 1 };
  if (!iframeOk) fail('iframe 子框架真实点击失败');
  await framePage.screenshot({ path: path.join(out, 'iframe.png') });
  report.screenshots.push('iframe.png');
  await framePage.close();

  // ---------- 390px 移动触控与无横向溢出
  console.log('检查 390px 移动触控选站与横向溢出');
  const mobile = await browser.newPage();
  await mobile.setViewport({ width: 390, height: 844, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  await setup(mobile, 'mobile');
  await mobile.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await wait(mobile, () => window.__beijingMap && window.__beijingMap.ready === true, null, 120000);
  await wait(mobile, () => { const im = document.querySelector('#ph-img'); return !!(im && im.complete && im.naturalWidth >= 400); }, null, 60000);
  const mobileInitial = await mobile.evaluate(() => ({ innerWidth, scrollWidth: document.documentElement.scrollWidth, bodyScrollWidth: document.body.scrollWidth, canvasWidth: document.getElementById('gl').clientWidth, maxTouchPoints: navigator.maxTouchPoints }));
  const mobileTarget = order[1];
  await mobile.tap('#panel [data-tab="list"]');
  await mobile.tap('#view-list .item[data-id="' + mobileTarget + '"]');
  await wait(mobile, ({ id }) => window.__beijingMap.state().activeId === id && window.__beijingMap.pin(id)?.glow > 0.995, { id: mobileTarget }, 30000);
  await wait(mobile, () => { const im = document.querySelector('#ph-img'); return !!(im && im.complete && im.naturalWidth >= 400); }, null, 30000);
  const mobileState = await mobile.evaluate(({ expected }) => ({
    active: window.__beijingMap.state().activeId, expected, innerWidth,
    scrollWidth: document.documentElement.scrollWidth, bodyScrollWidth: document.body.scrollWidth,
    overflow: document.documentElement.scrollWidth > innerWidth || document.body.scrollWidth > innerWidth,
    canvasWidth: document.getElementById('gl').clientWidth, photo: document.querySelector('#ph-img')?.naturalWidth || 0,
    title: document.querySelector('#view-detail h2')?.textContent || '', caption: document.querySelector('#view-detail figcaption')?.textContent || '',
    maxTouchPoints: navigator.maxTouchPoints
  }), { expected: mobileTarget });
  const mobileOk = !mobileState.overflow && mobileInitial.scrollWidth <= mobileInitial.innerWidth && mobileState.maxTouchPoints >= 1 && mobileState.active === mobileTarget && mobileState.photo >= 400 && mobileState.title.length > 0;
  report.checks.mobile = { pass: mobileOk, initial: mobileInitial, afterTap: mobileState };
  if (!mobileOk) fail('移动端布局、触控选站或横向溢出检查失败');
  await mobile.screenshot({ path: path.join(out, 'mobile.png') });
  report.screenshots.push('mobile.png');
  await mobile.close();

  // ---------- 运行时零外部请求、零 JS 错误
  report.checks.noExternalRequests = report.externalRequests.length === 0 && report.denied.length === 0;
  report.checks.noJsErrors = report.errors.length === 0 && report.consoleErrors.length === 0;
  if (!report.checks.noExternalRequests) fail('运行时出现外部 HTTP/HTTPS 请求：' + JSON.stringify(report.denied.concat(report.externalRequests)));
  if (!report.checks.noJsErrors) fail('运行时捕获 JS 或控制台错误');

  // ---------- 最终 SHA 绑定
  report.finalSha256 = sha256(target);
  report.finalBytes = fsSync.statSync(target).size;
  report.sha256Matches = report.finalSha256 === targetSha256 && report.finalBytes === targetBytes;
  report.checks.sha256Binding = { targetSha256, finalSha256: report.finalSha256, targetBytes, finalBytes: report.finalBytes, pass: report.sha256Matches };
  if (!report.sha256Matches) fail('最终 HTML 在验收期间被修改，SHA-256 不一致');

  report.checks.stationList = { total: report.stations.length, passed: report.stations.filter((s) => s.passed).length, pass: report.stations.length === 20 && report.stations.every((s) => s.passed) };
  if (!report.checks.stationList.pass) fail('20 站列表/详情验收未全部通过');

  report.pass = report.issues.length === 0 &&
    report.checks.stationList.pass &&
    report.checks.pinClick.hit === true &&
    report.checks.autoProgress.advanced === true &&
    report.checks.pause.stable === true &&
    report.checks.tourEnd.stoppedAtLastNoLoop === true &&
    report.checks.frozenFrame.pass === true &&
    report.checks.collapsedControls.pass === true &&
    report.checks.iframe.pass === true &&
    report.checks.mobile.pass === true &&
    report.checks.noExternalRequests === true &&
    report.checks.noJsErrors === true &&
    report.sha256Matches === true;
} catch (error) {
  report.errors.push(String(error && error.stack ? error.stack : error));
  fail('验收中止：' + (error && error.message ? error.message : String(error)));
  report.pass = false;
} finally {
  await save();
  if (browser) await browser.close();
  console.log(JSON.stringify({ pass: report.pass, stations: report.stations.length, passedStations: report.stations.filter((s) => s.passed).length, issues: report.issues, errors: report.errors, consoleErrors: report.consoleErrors, externalRequests: report.externalRequests.length, sha256: report.targetSha256 }, null, 2));
}
process.exitCode = report.pass ? 0 : 1;
