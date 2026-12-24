import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import sharp from 'sharp';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const province = 'shanxi';
const key = '__' + province + 'Map';
const dataset = '__' + province.toUpperCase() + '_DATA__';
const target = path.join(root, 'dist', province + '-3d-travel-map.html');
const url = pathToFileURL(target).href;
const out = path.join(root, 'verify');
await fs.mkdir(out, { recursive: true });
const report = { province, target, sha256: (await import('node:crypto')).createHash('sha256').update(await fs.readFile(target)).digest('hex'), date: new Date().toISOString(), stations: [], checks: {}, denied: [], errors: [], issues: [] };
const fail = message => { report.issues.push(message); console.error('ISSUE', message); };
const wait = (page, fn, arg = null, timeout = 90000) => page.waitForFunction(fn, { timeout, polling: 200 }, arg);
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
const save = async () => {
  await fs.writeFile(path.join(out, 'report.json'), JSON.stringify(report, null, 2));
  await fs.writeFile(path.join(out, 'verification-summary.json'), JSON.stringify({ pass: !!report.pass, province, stations: report.stations.length, errors: report.errors, issues: report.issues, checks: report.checks }, null, 2));
};
let browser;
async function setupPage(page, intercept = false) {
  page.setDefaultTimeout(90000);
  await page.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  page.on('pageerror', e => report.errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') report.errors.push(m.text()); });
  if (intercept) {
    await page.setRequestInterception(true);
    page.on('request', req => {
      if (/^https?:/i.test(req.url())) { report.denied.push(req.url()); req.abort(); }
      else req.continue();
    });
  }
  page.on('request', req => { if (/^https?:/i.test(req.url())) report.denied.push(req.url()); });
}
try {
  console.log('打开离线成品', target);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, timeout: 90000, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await setupPage(page, true);
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await wait(page, k => window[k]?.ready === true, key, 120000);
  report.data = await page.evaluate(D => window[D].attractions.map(a => ({ id: a.id, name: a.name, tier: a.tier, lng: a.lng, lat: a.lat, coords: a.coordSource, coordNotes: a.coordNotes, photoLink: a.photo.page, author: a.photo.artist, license: a.photo.license, photoSize: [a.photo.w, a.photo.h], highlights: a.highlights, tips: a.tips, practical: a.practical })), dataset);
  report.ids = await page.evaluate(k => window[k].stops.map(s => s.id), key);
  report.checks.offlineAllAssets = await page.evaluate(D => window[D].attractions.every(a => a.photo.src.startsWith('data:image/')), dataset);
  if (!report.checks.offlineAllAssets) fail('存在未内联的照片');
  report.tierRendering = await page.evaluate(({ k, D }) => window[k].stops.map(s => {
    const pin = window[k].pin(s.id), tier = window[D].tiers[s.tier];
    return { id: s.id, tier: s.tier, color: pin.ringColor, expectedColor: tier.color, height: pin.height, radius: pin.radius };
  }), { k: key, D: dataset });
  const tierHeights = { S:6.6, A:4.7, B:3.3 };
  if (report.tierRendering.some(x => x.color.toLowerCase() !== x.expectedColor.toLowerCase() || x.height !== tierHeights[x.tier] || x.height <= 0)) fail('图钉颜色或高度与等级配置不一致');
  await wait(page, () => document.querySelector('#ph-img')?.complete && document.querySelector('#ph-img').naturalWidth >= 400);
  await page.screenshot({ path: path.join(out, 'overview.png') });
  console.log('检测自动推进和暂停');
  await page.click('#t-play');
  await wait(page, k => window[k].state().tour.index >= 1, key);
  report.checks.autoProgress = true;
  await page.click('#t-play');
  const pausedBefore = await page.evaluate(k => window[k].state().tour, key);
  await pause(500);
  const pausedAfter = await page.evaluate(k => window[k].state().tour, key);
  report.checks.pause = { state: pausedAfter, before: pausedBefore };
  if (!pausedAfter.paused || pausedAfter.phase !== pausedBefore.phase || pausedAfter.t !== pausedBefore.t) fail('暂停没有冻结导览计时');
  console.log('逐个通过真实列表按钮检查', report.ids.length, '站');
  for (let i = 0; i < report.ids.length; i++) {
    const id = report.ids[i];
    console.log('站点', i + 1, '/', report.ids.length, id);
    await page.click('#panel [data-tab="list"]');
    await page.click('#view-list .item[data-id="' + id + '"]');
    await wait(page, ({ k, id }) => window[k].state().activeId === id && window[k].pin(id)?.glow > 0.995, { k: key, id });
    await wait(page, () => document.querySelector('#ph-img')?.complete && document.querySelector('#ph-img').naturalWidth >= 400);
    const row = await page.evaluate(({ k, D, id }) => {
      const app = window[k], a = window[D].attractions.find(x => x.id === id), pin = app.pin(id), xy = app.project(a.lng, a.lat), img = document.querySelector('#ph-img'), cap = document.querySelector('#view-detail figcaption');
      return { id, title: document.querySelector('#view-detail h2')?.textContent, expected: app.stops.find(x => x.id === id).name, active: app.state().activeId, pin: { x: pin.x, z: pin.z, glow: pin.glow, light: pin.emissive, halo: pin.haloOpacity, beam: pin.beam, activeLabel: pin.labelOn }, xy, image: { width: img?.naturalWidth, src: img?.currentSrc || img?.src, caption: cap?.textContent || '' }, photo: a.photo.page, coord: a.coordSource, counts: [document.querySelectorAll('#view-detail .sec:not(.tips) li').length, document.querySelectorAll('#view-detail .sec.tips li').length], booking: a.practical.booking, practical: [...document.querySelectorAll('#view-detail .prac dd')].map(x=>x.textContent.trim()), sources: document.querySelector('#view-detail .srcs')?.textContent || '', summary: document.querySelector('#view-detail .summary')?.textContent || '', highlightCount: a.highlights.length, uniqueHighlightCount: new Set(a.highlights).size, tipCount: a.tips.length, practicalFields: Object.fromEntries(['ticket','booking','hours','transport','bestSeason','duration'].map(k=>[k,a.practical[k]])) };
    }, { k: key, D: dataset, id });
    const checks = { title: row.title === row.expected, active: row.active === id, coord: Math.hypot(row.pin.x - row.xy.x, row.pin.z - row.xy.z) < 0.001, glow: row.pin.glow > 0.995 && row.pin.light > 1.2 && row.pin.halo > 0.7 && row.pin.beam, activeLabel: row.pin.activeLabel, photo: row.image.width >= 400 && row.image.src.startsWith('data:image/'), attribution: row.image.caption.includes('图片来源') && row.image.caption.includes('·'), sources: /^https?:\/\//.test(row.photo) && /^https?:\/\//.test(row.coord), content: row.counts[0] >= 4 && row.counts[1] >= 3 && row.uniqueHighlightCount>=4 && row.highlightCount>=4 && row.tipCount>=3 && row.practical.length>=6 && Object.values(row.practicalFields).every(Boolean) && !!row.booking && !!row.summary && row.sources.length>10 };
    report.stations.push({ ...row, checks });
    const failed = Object.entries(checks).filter(([, ok]) => !ok).map(([name]) => name);
    if (failed.length) fail(id + ' 站点检查失败：' + failed.join(','));
    await page.screenshot({ path: path.join(out, 'station_' + String(i).padStart(2, '0') + '_' + id + '.jpg'), type: 'jpeg', quality: 88 });
  }
  console.log('检测末站真实按钮启动与结束');
  await page.click('#btn-reset');
  await wait(page, k => !window[k].state().tour.on, key);
  await page.click('#panel [data-tab="list"]');
  await page.click('#view-list .item[data-id="' + report.ids.at(-1) + '"]');
  await wait(page, k => window[k].pin(window[k].stops.at(-1).id).glow > 0.995, key);
  await page.click('#t-play');
  await wait(page, k => window[k].state().tour.phase === 'done', key, 120000);
  report.checks.completeTour = await page.evaluate(k => window[k].state().tour, key);
  if (report.checks.completeTour.on || report.checks.completeTour.paused || report.checks.completeTour.index !== report.ids.length - 1) fail('末站导览没有保持停止状态');
  await save();
  await page.evaluate(k => { window[k].setAnim(false); window[k].setCamera({ target: { x: 0, y: 0.6, z: 2 }, dist: 120, theta: -0.3, phi: 0.9 }); }, key);
  await wait(page, k => window[k].state().settled === true, key);
  await pause(700);
  const a = await sharp(await page.screenshot()).raw().toBuffer({ resolveWithObject: true });
  await pause(350);
  const b = await sharp(await page.screenshot()).raw().toBuffer({ resolveWithObject: true });
  let changed = 0;
  for (let i = 0; i < a.data.length; i += a.info.channels) if (Math.abs(a.data[i] - b.data[i]) + Math.abs(a.data[i + 1] - b.data[i + 1]) + Math.abs(a.data[i + 2] - b.data[i + 2]) > 30) changed++;
  report.checks.stillPixel = changed;
  if (changed) fail('静止画面有 ' + changed + ' 个明显变化像素');
  await page.click('#btn-close');
  await wait(page, k => window[k].state().panelOpen === false, key);
  await wait(page, k => window[k].state().settled, key, 120000);
  let before = await page.evaluate(k => window[k].state(), key);
  let panWitness = null;
  for (const candidate of [
    { from:[460,410], to:[610,465], right:false },
    { from:[460,410], to:[610,465], right:true },
    { from:[610,410], to:[460,465], right:true }
  ]) {
    if (candidate.right) await page.evaluate(k => window[k].setCamera({ target:{x:0,y:.6,z:2}, dist:120, theta:-.3,phi:.9 }), key);
    await wait(page, k => window[k].state().settled, key, 120000);
    before = await page.evaluate(k => window[k].state(), key);
    await page.mouse.move(candidate.from[0],candidate.from[1]); await page.mouse.down(); await page.mouse.move(candidate.to[0],candidate.to[1],{steps:8}); await page.mouse.up();
    await wait(page, ({k,x,z}) => Math.hypot(window[k].state().cam.target[0]-x,window[k].state().cam.target[2]-z)>2, {k:key,x:before.cam.target[0],z:before.cam.target[2]},120000).catch(()=>{});
    const drag = await page.evaluate(k => window[k].state(),key);
    const pan = Math.hypot(drag.cam.target[0]-before.cam.target[0],drag.cam.target[2]-before.cam.target[2]);
    panWitness={candidate,before,drag,pan};
    if(pan>=1)break;
  }
  report.checks.collapsedWitness=panWitness; await save();
  const drag=panWitness.drag;
  await page.mouse.wheel({ deltaY: -260 });
  await wait(page,({k,d})=>window[k].state().settled&&window[k].state().cam.dist<d,{k:key,d:drag.cam.dist-1},120000).catch(()=>{});
  await pause(1800);
  const zoom = await page.evaluate(k => window[k].state(), key);
  await page.mouse.move(550, 420); await page.mouse.down({ button: 'right' }); await page.mouse.move(670, 475, { steps: 8 }); await page.mouse.up({ button: 'right' });
  await wait(page,({k,theta})=>window[k].state().settled&&Math.abs(window[k].state().cam.theta-theta)>.08,{k:key,theta:zoom.cam.theta},120000).catch(()=>{});
  await pause(800);
  const rot = await page.evaluate(k => window[k].state(), key);
  report.checks.collapsed = { closed: !panWitness.before.panelOpen, pan: panWitness.pan, panCandidate:panWitness.candidate, panBefore:panWitness.before.cam.target, panAfter:drag.cam.target, zoomBefore: drag.cam.dist, zoomAfter: zoom.cam.dist, rotationBefore: zoom.cam.theta, rotationAfter: rot.cam.theta };
  if (panWitness.before.panelOpen || report.checks.collapsed.pan < 1 || zoom.cam.dist >= drag.cam.dist || Math.abs(rot.cam.theta - zoom.cam.theta) < 0.02) fail('侧栏收起后地图控制失败');
  const clickTarget = await page.evaluate(k => {
    const canvas = document.getElementById('gl');
    for (const s of window[k].stops) {
      const p = window[k].pin(s.id);
      if (!p.screen || !p.baseScreen) continue;
      const y = (p.screen.y + p.baseScreen.y) / 2;
      if (p.screen.x > 15 && p.screen.x < innerWidth - 15 && y > 15 && y < innerHeight - 65 && document.elementFromPoint(p.screen.x, y) === canvas) return { id: s.id, x: p.screen.x, y };
    }
    return null;
  }, key);
  report.checks.clickTarget = clickTarget;
  if (!clickTarget) fail('收起侧栏后没有可见图钉可点击');
  else {
    await page.mouse.click(clickTarget.x, clickTarget.y);
    await wait(page, ({ k, id }) => window[k].state().activeId === id, { k: key, id: clickTarget.id }, 15000).catch(() => {});
    report.checks.clickSelected = await page.evaluate(k => window[k].state().activeId, key);
    if (report.checks.clickSelected !== clickTarget.id) fail('收起侧栏后可见图钉点击未命中 ' + clickTarget.id);
  }
  await page.screenshot({ path: path.join(out, 'collapsed.png') });
  await page.close();
  await save();
  console.log('检测 iframe 和移动端实际触控');
  await fs.writeFile(path.join(out, 'iframe-test.html'), '<!doctype html><meta charset="utf-8"><body style="margin:0"><iframe id="f" src="' + url + '" style="border:0;width:100%;height:760px"></iframe></body>');
  const framePage = await browser.newPage();
  await framePage.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await setupPage(framePage, true);
  await framePage.goto(pathToFileURL(path.join(out, 'iframe-test.html')).href, { waitUntil: 'domcontentloaded', timeout: 120000 });
  const child = framePage.frames().find(f => f.url() === url);
  if (!child) fail('iframe 子框架不存在');
  else {
    await wait(child, k => window[k]?.ready === true, key, 120000);
    await child.click('#panel [data-tab="list"]');
    await child.click('#view-list .item[data-id="' + report.ids[3] + '"]');
    await wait(child, ({ k, id }) => window[k].state().activeId === id, { k: key, id: report.ids[3] });
    report.checks.iframe = await child.evaluate(k => ({ ready: true, station: window[k].state().activeId, canvasWidth: document.getElementById('gl').clientWidth, photo: document.querySelector('#ph-img').naturalWidth }), key);
    if (report.checks.iframe.station !== report.ids[3] || report.checks.iframe.canvasWidth < 800 || report.checks.iframe.photo < 400) fail('iframe 内初始化和真实详情点击失败');
    await child.evaluate(k => window[k].setAnim(false), key);
  }
  await framePage.screenshot({ path: path.join(out, 'iframe.png') });
  await framePage.close();
  const mobile = await browser.newPage();
  await mobile.setViewport({ width: 390, height: 844, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  await setupPage(mobile);
  await mobile.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await wait(mobile, k => window[k]?.ready === true, key, 120000);
  await mobile.tap('#panel [data-tab="list"]');
  await mobile.tap('#view-list .item[data-id="' + report.ids[1] + '"]');
  await wait(mobile, k => window[k].state().activeId === window[k].stops[1].id, key);
  await wait(mobile, () => document.querySelector('#ph-img')?.complete && document.querySelector('#ph-img').naturalWidth >= 400);
  report.checks.mobile = await mobile.evaluate(k => ({ overflow: document.documentElement.scrollWidth > innerWidth, canvasWidth: document.getElementById('gl').clientWidth, photo: document.querySelector('#ph-img').naturalWidth, active: window[k].state().activeId, expected: window[k].stops[1].id, touch: navigator.maxTouchPoints }), key);
  if (report.checks.mobile.overflow || report.checks.mobile.photo < 400 || report.checks.mobile.active !== report.checks.mobile.expected || report.checks.mobile.touch < 1) fail('移动端布局或真实触控失败');
  await mobile.screenshot({ path: path.join(out, 'mobile.png') });
  await mobile.close();
  report.checks.noNetworkRequests = report.denied.length === 0;
  if (report.errors.length) fail('浏览器捕获脚本或控制台错误');
  report.pass = report.issues.length === 0 && report.stations.length === report.ids.length;
} catch (error) {
  report.errors.push(error.stack || error.message);
  fail('验收中止：' + error.message);
  report.pass = false;
} finally {
  await save();
  if (browser) await browser.close();
  console.log(JSON.stringify({ pass: report.pass, stations: report.stations.length, issues: report.issues, errors: report.errors }, null, 2));
}
process.exitCode = report.pass ? 0 : 1;
