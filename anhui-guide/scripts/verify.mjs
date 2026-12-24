// 安徽 3D 旅行导览地图 —— 真实 Chrome (Puppeteer) 全量验收
// 运行: node scripts/verify.mjs （要求 dist/anhui-3d-travel-map.html 已构建；冻结像素差分调用 py -3 scripts/pixel_diff.py）
import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const province = 'anhui';
const key = '__anhuiMap';
const dataset = '__ANHUI_DATA__';
const target = path.join(root, 'dist', province + '-3d-travel-map.html');
const url = pathToFileURL(target).href;
const out = path.join(root, 'verify');
const hist = path.join(out, 'failed-history');
await fs.mkdir(out, { recursive: true });
await fs.mkdir(hist, { recursive: true });
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const stamp = new Date().toISOString().replace(/[:.]/g, '-');
const sha256 = async (fp) => createHash('sha256').update(await fs.readFile(fp)).digest('hex');

// 旧报告（含失败报告）一律先归档到 verify/failed-history，成功运行也不会抹掉失败历史
for (const name of ['report.json', 'verification-summary.json']) {
  try {
    const prev = await fs.readFile(path.join(out, name), 'utf8');
    try { await fs.stat(path.join(hist, name.replace('.json', '') + '-' + stamp + '.json')); } catch (_) {}
    await fs.writeFile(path.join(hist, name.replace('.json', '') + '-' + stamp + '.json'), prev);
  } catch (_) { /* 首次运行无旧报告 */ }
}

const report = { province, target: path.relative(root, target), date: new Date().toISOString(), sha256: null, sha256End: null, shaMatch: false, bytes: 0, stations: [], checks: {}, denied: [], errors: [], issues: [] };
const fail = (message) => { report.issues.push(message); console.error('ISSUE', message); };
const wait = (page, fn, arg = null, timeout = 90000) => page.waitForFunction(fn, { timeout, polling: 200 }, arg);
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const save = async () => {
  const temp = path.join(out, 'report.next.json');
  await fs.writeFile(temp, JSON.stringify(report, null, 2));
  await fs.rename(temp, path.join(out, 'report.json'));
  const summary = {
    pass: !!report.pass, province, target: report.target, date: report.date, sha256: report.sha256, sha256End: report.sha256End, shaMatch: report.shaMatch,
    bytes: report.bytes, chrome: report.chrome || null, stations: report.stations.length, denied: report.denied, errors: report.errors, issues: report.issues, checks: report.checks
  };
  await fs.writeFile(temp, JSON.stringify(summary, null, 2));
  await fs.rename(temp, path.join(out, 'verification-summary.json'));
  if (!report.pass) {
    await fs.writeFile(path.join(hist, 'report-FAILED-' + stamp + '.json'), JSON.stringify(report, null, 2));
    await fs.writeFile(path.join(hist, 'summary-FAILED-' + stamp + '.json'), JSON.stringify(summary, null, 2));
  }
};

let browser;
function hook(page, tag) {
  page.setDefaultTimeout(90000);
  page.on('pageerror', (e) => report.errors.push('[' + tag + '] ' + (e.message || String(e))));
  page.on('console', (m) => { if (m.type() === 'error') report.errors.push('[' + tag + '] ' + m.text()); });
}
async function setupPage(page, tag) {
  hook(page, tag);
  await page.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  await page.setRequestInterception(true);
  page.on('request', (req) => {
    if (/^https?:/i.test(req.url())) { report.denied.push('[' + tag + '] ' + req.url()); req.abort(); }
    else req.continue();
  });
}

let mainPage = null;
try {
  let st;
  try { st = await fs.stat(target); } catch (_) { fail('正式成品不存在：' + target); throw new Error('target missing'); }
  if (!st.size) { fail('正式成品为空文件'); throw new Error('target empty'); }
  report.sha256 = await sha256(target);
  report.bytes = st.size;
  console.log('打开离线成品', target, 'bytes=' + st.size, 'sha256=' + report.sha256);

  browser = await puppeteer.launch({
    executablePath: CHROME, headless: true, timeout: 90000,
    args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist']
  });
  report.chrome = await browser.version();

  const page = await browser.newPage();
  mainPage = page;
  await page.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await setupPage(page, 'main');
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await wait(page, (k) => window[k] && window[k].ready === true, key, 120000);

  // ---------- A. 数据、内联与页码检查 ----------
  report.data = await page.evaluate((D) => ({
    ids: window[D].attractions.map((a) => a.id), names: window[D].attractions.map((a) => a.name),
    order: window[D].order.slice(), tiers: Object.keys(window[D].tiers),
    licenseUnconfirmed: window[D].attractions.filter((a) => a.photo.licenseUnconfirmed).map((a) => a.id),
    photos: window[D].attractions.map((a) => ({ id: a.id, file: a.photo.file, w: a.photo.w, h: a.photo.h, artist: a.photo.artist, license: a.photo.license, page: a.photo.page, checked: a.photo.checked, licenseUnconfirmed: a.photo.licenseUnconfirmed })),
    assets: Object.keys(window[D].assets),
    credits: (document.getElementById('credits')?.textContent || ''),
    externalSrc: Array.from(document.querySelectorAll('script[src],link[rel="stylesheet"][href],img[src^="http"],iframe[src^="http"],source[src^="http"],audio[src^="http"],video[src^="http"]')).map((el) => el.outerHTML.slice(0, 120)),
    inlineAssets: Object.values(window[D].assets).every((v) => typeof v === 'string' && v.startsWith('data:image/')),
    inlinePhotos: window[D].attractions.every((a) => typeof a.photo.src === 'string' && a.photo.src.startsWith('data:image/jpeg;base64,')),
    tiersMeta: window[D].tiers
  }), dataset);
  report.ids = await page.evaluate((k) => window[k].stops.map((s) => s.id), key);
  report.checks.data = {
    stationCount20: report.data.ids.length === 20 && new Set(report.data.ids).size === 20,
    orderMatches: JSON.stringify(report.data.order) === JSON.stringify(report.ids),
    inlineAssets: report.data.inlineAssets, inlinePhotos: report.data.inlinePhotos, externalSrcCount: report.data.externalSrc.length,
    creditsDisclaimer: report.data.credits.includes('以官方当日公告为准') && report.data.credits.includes('照片许可与授权警示'),
    licenseUnconfirmed: report.data.licenseUnconfirmed,
    allCheckedTrue: report.data.photos.every((p) => p.checked === true),
    photoMetaComplete: report.data.photos.every((p) => !!p.artist && !!p.license && /^https?:\/\//.test(p.page) && p.w >= 400 && p.h >= 400),
    orderFirstLast: [report.data.order[0], report.data.order[report.data.order.length - 1]]
  };
  if (!report.checks.data.stationCount20) fail('站点数量或 id 唯一性不合格');
  if (!report.checks.data.orderMatches) fail('order 与 stops 顺序不一致');
  if (!report.checks.data.inlineAssets || !report.checks.data.inlinePhotos) fail('存在未内联的素材或照片');
  if (report.checks.data.externalSrcCount) fail('HTML 中存在外部 src/href 资源：' + report.data.externalSrc.join(' | '));
  if (!report.checks.data.creditsDisclaimer) fail('页面永久免责声明缺失（动态信息/授权警示）');
  if (!report.checks.data.photoMetaComplete) fail('照片元数据或尺寸不完整');
  if (!report.checks.data.allCheckedTrue) fail('存在未核验照片');
  // 图钉高度与等级：S 最高、A 次之、B 最矮
  report.checks.pinHeights = await page.evaluate(({ k, D }) => window[k].stops.map((s) => ({ id: s.id, tier: s.tier, height: window[k].pin(s.id).height, radius: window[k].pin(s.id).radius, color: window[k].pin(s.id).ringColor, expect: window[D].tiers[s.tier].color })), { k: key, D: dataset });
  if (report.checks.pinHeights.some((x) => !(x.height > 0) || x.color.toLowerCase() !== x.expect.toLowerCase())) fail('图钉高度或颜色与等级配置不一致');
  const hs = { S: 0, A: 0, B: 0 };
  for (const x of report.checks.pinHeights) hs[x.tier] = Math.max(hs[x.tier], x.height);
  if (!(hs.S > hs.A && hs.A > hs.B)) fail('图钉高度未按 S>A>B 分级：' + JSON.stringify(hs));

  await wait(page, () => document.querySelector('#ph-img') && document.querySelector('#ph-img').complete && document.querySelector('#ph-img').naturalWidth >= 400);
  await page.screenshot({ path: path.join(out, 'overview.png') });

  // ---------- B. 自动导览推进 + 暂停冻结 + 恢复 ----------
  console.log('检测自动导览推进、暂停冻结与恢复');
  const tour0 = await page.evaluate((k) => window[k].state().tour, key);
  await page.click('#t-play');
  await wait(page, (k) => window[k].state().tour.on === true, key, 15000);
  await wait(page, (k) => window[k].state().tour.index >= 1, key, 120000);
  const adv = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId, secondId: window[k].stops[1].id }), key);
  await page.click('#t-play');
  await wait(page, (k) => window[k].state().tour.paused === true, key, 15000);
  const pausedBefore = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId, btn: document.getElementById('t-play').textContent }), key);
  await pause(700);
  const pausedAfter = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId, btn: document.getElementById('t-play').textContent }), key);
  await page.click('#t-play');
  await wait(page, (k) => window[k].state().tour.paused === false && window[k].state().tour.on === true, key, 15000);
  const resumed = await page.evaluate((k) => window[k].state().tour, key);
  await page.click('#btn-reset');
  await wait(page, (k) => window[k].state().tour.on === false, key, 15000);
  const frozenOk = pausedAfter.tour.paused === true && pausedAfter.tour.t === pausedBefore.tour.t && pausedAfter.tour.phase === pausedBefore.tour.phase && pausedAfter.activeId === pausedBefore.activeId;
  report.checks.autoTour = { initial: tour0, advanced: adv.tour, activeMatchesSecond: adv.activeId === adv.secondId, paused: { before: pausedBefore, after: pausedAfter, frozen: frozenOk }, resumed };
  if (!(adv.tour.index >= 1)) fail('自动导览未推进到下一站');
  if (adv.activeId !== adv.secondId) fail('导览推进后激活站不是下一站');
  if (!frozenOk) fail('暂停后导览计时未冻结（t/phase/activeId 发生变化）');
  if (!(resumed.on === true && resumed.paused === false)) fail('暂停后未恢复导览');

  // ---------- C. 20 站真实列表点击 + 字段/照片/署名/坐标/内容 ----------
  console.log('逐个通过真实列表按钮检查', report.ids.length, '站');
  for (let i = 0; i < report.ids.length; i++) {
    const id = report.ids[i];
    console.log('站点', i + 1, '/', report.ids.length, id);
    await page.click('#panel [data-tab="list"]');
    await page.click('#view-list .item[data-id="' + id + '"]');
    await wait(page, ({ k, id }) => window[k].state().activeId === id && window[k].pin(id) && window[k].pin(id).glow > 0.995, { k: key, id }, 60000);
    await wait(page, () => document.querySelector('#ph-img') && document.querySelector('#ph-img').complete && document.querySelector('#ph-img').naturalWidth >= 400, null, 60000);
    const row = await page.evaluate(({ k, D, id }) => {
      const app = window[k], a = window[D].attractions.find((x) => x.id === id), pin = app.pin(id), xy = app.project(a.lng, a.lat);
      const img = document.querySelector('#ph-img'), capEl = document.querySelector('#view-detail figcaption'), cap = capEl ? capEl.textContent : '';
      const dnote = document.querySelector('#view-detail .dyn-note'), objk = document.querySelector('#view-detail .objkind');
      const lnote = document.querySelector('#view-detail .license-note'), lwarn = document.querySelector('#view-detail .license-warn');
      const aLink = capEl ? capEl.querySelector('a[href]') : null;
      const loc = document.querySelector('#view-detail .loc');
      return {
        id, name: a.name, expected: app.stops.find((x) => x.id === id).name, title: document.querySelector('#view-detail h2') ? document.querySelector('#view-detail h2').textContent : '', active: app.state().activeId,
        pin: { x: pin.x, z: pin.z, glow: pin.glow, light: pin.emissive, halo: pin.haloOpacity, beam: pin.beam, activeLabel: pin.labelOn, ringColor: pin.ringColor, height: pin.height, tier: pin.tier, tierColor: window[D].tiers[a.tier].color },
        xy,
        image: { width: img ? img.naturalWidth : 0, height: img ? img.naturalHeight : 0, fullInline: !!img && (img.src || '').startsWith('data:image/jpeg;base64,') },
        caption: cap.slice(0, 700), captionAuthor: cap.includes('作者：' + a.photo.artist), captionLicense: cap.includes('授权：' + a.photo.license), captionPageLink: !!aLink && aLink.getAttribute('href') === a.photo.page,
        fields: {
          coordSource: a.coordSource, coordNotes: a.coordNotes, objectKind: a.objectKind, booking: a.booking, level: a.level, photoPage: a.photo.page,
          highlightsApi: a.highlights.length, tipsApi: a.tips.length, practical: a.practical, practicalAll: ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'].every((kk) => String(a.practical[kk] || '').trim().length > 0),
          sources: a.sources, sourcesOk: Array.isArray(a.sources) && a.sources.some((u) => /^https?:\/\//.test(u)),
          licenseUnconfirmed: a.photo.licenseUnconfirmed, checked: a.photo.checked
        },
        dom: {
          highlightsLi: document.querySelectorAll('#view-detail .sec:not(.tips) li').length, tipsLi: document.querySelectorAll('#view-detail .sec.tips li').length,
          pracDt: document.querySelectorAll('#view-detail dl.prac dt').length, dynNote: dnote ? dnote.textContent : '', objkind: objk ? objk.textContent : '',
          licenseNote: lnote ? lnote.textContent : '', licenseWarnCount: lwarn ? 1 : 0, sourcesLinks: document.querySelectorAll('#view-detail .srcs a').length,
          listCount: document.querySelectorAll('#view-list .item').length, loc: loc ? loc.textContent : '',
          locHasCoords: !!loc && loc.textContent.includes(a.lat.toFixed(4)) && loc.textContent.includes(a.lng.toFixed(4))
        }
      };
    }, { k: key, D: dataset, id });
    const checks = {
      title: row.title === row.expected, active: row.active === id,
      coord: Math.hypot(row.pin.x - row.xy.x, row.pin.z - row.xy.z) < 0.001,
      pinGlow: row.pin.glow > 0.995 && row.pin.light > 1.2 && row.pin.halo > 0.7 && row.pin.beam && row.pin.activeLabel,
      tierColor: row.pin.ringColor.toLowerCase() === row.pin.tierColor.toLowerCase(),
      photo: row.image.width >= 400 && row.image.fullInline,
      attribution: row.captionAuthor && row.captionLicense && row.captionPageLink && row.caption.includes('图片来源'),
      coordinateFields: !!row.fields.coordSource && !!row.fields.coordNotes && !!row.fields.objectKind && !!row.fields.booking && !!row.fields.level,
      content: row.fields.highlightsApi >= 5 && row.fields.tipsApi >= 3 && row.dom.highlightsLi >= 5 && row.dom.tipsLi >= 3,
      practical: row.fields.practicalAll && row.dom.pracDt >= 6,
      dynNote: row.dom.dynNote.includes('以官方当日公告为准'),
      objkind: row.dom.objkind.includes(row.fields.objectKind),
      licenseNote: row.dom.licenseNote.includes('checked') && row.dom.licenseNote.includes('不等于'),
      licenseWarn: row.dom.licenseWarnCount === (row.fields.licenseUnconfirmed ? 1 : 0),
      sources: /^https?:\/\//.test(row.fields.photoPage) && row.fields.sourcesOk && row.dom.sourcesLinks >= 1,
      listCount: row.dom.listCount === 20, loc: row.dom.locHasCoords
    };
    report.stations.push({ ...row, checks });
    const failed = Object.entries(checks).filter(([, ok]) => !ok).map(([n]) => n);
    if (failed.length) fail(id + ' 站点检查失败：' + failed.join(','));
    await page.screenshot({ path: path.join(out, 'station_' + String(i).padStart(2, '0') + '_' + id + '.jpg'), type: 'jpeg', quality: 88 });
  }
  await save();

  // ---------- D. 末站完整导览停止且不回首站 ----------
  console.log('检测末站真实按钮启动与结束（不回首站）');
  const lastId = report.ids[report.ids.length - 1];
  await page.click('#btn-reset');
  await wait(page, (k) => window[k].state().tour.on === false, key, 15000);
  await page.click('#panel [data-tab="list"]');
  await page.click('#view-list .item[data-id="' + lastId + '"]');
  await wait(page, ({ k, id }) => window[k].state().activeId === id && window[k].pin(id).glow > 0.995, { k: key, id: lastId }, 60000);
  await page.click('#t-play');
  await wait(page, (k) => window[k].state().tour.phase === 'done', key, 180000);
  const done1 = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId }), key);
  await pause(1500);
  const done2 = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId, firstId: window[k].stops[0].id }), key);
  const doneOk = done1.tour.on === false && done1.tour.paused === false && done1.tour.phase === 'done' && done1.tour.index === report.ids.length - 1 && done2.tour.index === report.ids.length - 1 && done2.tour.phase === 'done' && done2.activeId === lastId && done2.activeId !== done2.firstId;
  report.checks.tourComplete = { doneAt: done1, after1500ms: done2, noWrap: doneOk };
  if (!doneOk) fail('末站导览结束后状态异常或回首站：' + JSON.stringify(report.checks.tourComplete));
  await save();

  // ---------- E. 冻结画面像素差分为 0（Pillow） ----------
  console.log('检测冻结画面静止像素差分');
  await page.evaluate((k) => { window[k].setAnim(false); window[k].setCamera({ target: { x: 0, y: 0.6, z: 2 }, dist: 120, theta: -0.3, phi: 0.9 }); }, key);
  await wait(page, (k) => window[k].state().settled === true, key, 30000);
  await wait(page, () => { const t = document.getElementById('toast'); return !t || !t.classList.contains('show'); }, null, 15000).catch(() => {});
  await pause(1000);
  const fa = path.join(out, 'freeze_a.png'); const fb = path.join(out, 'freeze_b.png');
  await page.screenshot({ path: fa, type: 'png' });
  await pause(500);
  await page.screenshot({ path: fb, type: 'png' });
  const diff = spawnSync('py', ['-3', path.join(root, 'scripts', 'pixel_diff.py'), fa, fb, '30'], { encoding: 'utf8' });
  let diffJson = null;
  try { diffJson = JSON.parse((diff.stdout || '').trim().split(/\r?\n/).filter(Boolean).pop()); } catch (_) { diffJson = { changed: -1, raw: (diff.stdout || '') + (diff.stderr || '') }; }
  report.checks.frozenPixels = diffJson;
  if (!diffJson || diffJson.changed !== 0) fail('静止画面存在明显变化像素：' + JSON.stringify(diffJson));

  // ---------- F. 收起侧栏后真实鼠标平移/滚轮缩放/右键旋转 ----------
  console.log('检测收起侧栏后的真实鼠标控制');
  await page.click('#btn-close');
  await wait(page, (k) => window[k].state().panelOpen === false, key, 15000);
  await wait(page, (k) => window[k].state().settled === true, key, 20000);
  await pause(500);
  const before = await page.evaluate((k) => window[k].state(), key);
  await page.mouse.move(480, 420); await page.mouse.down(); await page.mouse.move(620, 475, { steps: 10 }); await page.mouse.up();
  await pause(600);
  const drag = await page.evaluate((k) => window[k].state(), key);
  await page.mouse.move(560, 420); await page.mouse.wheel({ deltaY: -500 });
  await pause(600);
  const zoom = await page.evaluate((k) => window[k].state(), key);
  await page.mouse.move(560, 420); await page.mouse.down({ button: 'right' }); await page.mouse.move(680, 470, { steps: 10 }); await page.mouse.up({ button: 'right' });
  await pause(600);
  const rot = await page.evaluate((k) => window[k].state(), key);
  const panDist = Math.hypot(drag.cam.target[0] - before.cam.target[0], drag.cam.target[2] - before.cam.target[2]);
  report.checks.collapsed = {
    closed: before.panelOpen === false, pan: panDist, zoomBefore: drag.cam.dist, zoomAfter: zoom.cam.dist, rotationBefore: zoom.cam.theta, rotationAfter: rot.cam.theta,
    camBefore: before.cam, camAfterPan: drag.cam, camAfterZoom: zoom.cam, camAfterRotate: rot.cam
  };
  if (before.panelOpen !== false) fail('侧栏未收起');
  if (!(panDist >= 1)) fail('收起侧栏后真实鼠标拖动未平移地图（pan=' + panDist.toFixed(3) + '）');
  if (!(zoom.cam.dist < drag.cam.dist)) fail('收起侧栏后真实滚轮未缩放地图（dist ' + drag.cam.dist + ' → ' + zoom.cam.dist + '）');
  if (!(Math.abs(rot.cam.theta - zoom.cam.theta) >= 0.02)) fail('收起侧栏后真实右键拖动未旋转地图（theta ' + zoom.cam.theta + ' → ' + rot.cam.theta + '）');
  await page.click('#reopen');
  await wait(page, (k) => window[k].state().panelOpen === true, key, 15000);
  report.checks.reopen = await page.evaluate((k) => window[k].state().panelOpen, key);
  await page.click('#btn-close');
  await wait(page, (k) => window[k].state().panelOpen === false, key, 15000);
  await wait(page, (k) => window[k].state().settled === true, key, 20000);
  await pause(500);
  await page.screenshot({ path: path.join(out, 'collapsed.png') });

  // ---------- G. 可见针柱：真实鼠标悬停 + 真实点击拾取（点击前 activeId 为别站） ----------
  console.log('检测可见针柱真实悬停与点击拾取');
  const grabCands = () => page.evaluate((k) => {
    const app = window[k]; const canvas = document.getElementById('gl'); const out = [];
    for (const s of app.stops) {
      const p = app.pin(s.id); if (!p.screen || !p.baseScreen) continue;
      const x = p.screen.x; const yMid = (p.screen.y + p.baseScreen.y) / 2;
      const ok = x > 24 && x < innerWidth - 24 && yMid > 24 && yMid < innerHeight - 96 && document.elementFromPoint(x, yMid) === canvas && document.elementFromPoint(x, p.baseScreen.y) === canvas;
      if (ok) out.push({ id: s.id, x, y: yMid, yHead: p.screen.y, yBase: p.baseScreen.y });
    }
    return out;
  }, key);
  // 先复位总览并等待相机稳定，再计算针柱屏幕坐标（相机复位前取到的坐标会失效）
  await page.click('#btn-reset');
  await wait(page, (k) => window[k].state().settled === true, key, 20000).catch(() => {});
  await pause(600);
  const spaced = (list) => list.filter((a) => list.every((b) => b.id === a.id || Math.hypot(b.x - a.x, b.yHead - a.yHead) > 36));
  let cands = spaced(await grabCands());
  report.checks.pinCandidates = { count: cands.length, ids: cands.map((c) => c.id) };
  let pickA = null, pickB = null, cands2 = [];
  for (const A of cands) {
    const beforeA = await page.evaluate((k) => window[k].state().activeId, key);
    if (beforeA === A.id) continue;
    const ax = A.x, ay = A.yHead;
    let clickedA = false, hvA = { hoverId: null, pointing: false }, attemptsA = 0;
    for (let attempt = 1; attempt <= 4 && !clickedA; attempt++) {
      attemptsA = attempt;
      await page.mouse.move(ax - 3, ay - 2); await pause(120);
      await page.mouse.move(ax, ay); await pause(180);
      hvA = await page.evaluate((k) => ({ hoverId: window[k].state().hoverId, pointing: document.getElementById('gl').classList.contains('pointing') }), key);
      await page.mouse.click(ax, ay);
      await wait(page, ({ k, id }) => window[k].state().activeId === id, { k: key, id: A.id }, 2500).then(() => true).catch(() => false);
      const nowA = await page.evaluate((k) => window[k].state().activeId, key);
      if (nowA === A.id) clickedA = true; else if (nowA !== beforeA) break;
      await pause(150);
    }
    if (!clickedA) continue;
    await wait(page, (k) => window[k].state().settled === true, key, 30000).catch(() => {});
    pickA = { id: A.id, beforeA, hoverId: hvA.hoverId, hoverPointing: hvA.pointing, activeAfterClick: A.id, attempts: attemptsA, point: { x: ax, y: ay } };
    // 点击针柱会聚焦镜头并打开详情：先用真实关闭按钮收起面板，再用总览按钮复位镜头
    if (await page.evaluate((k) => window[k].state().panelOpen, key)) {
      await page.click('#btn-close');
      await wait(page, (k) => window[k].state().panelOpen === false, key, 15000).catch(() => {});
    }
    await page.click('#btn-reset');
    await wait(page, (k) => window[k].state().settled === true, key, 30000).catch(() => {});
    await pause(600);
    if (await page.evaluate((k) => window[k].state().panelOpen, key)) {
      await page.click('#btn-close');
      await wait(page, (k) => window[k].state().panelOpen === false, key, 15000).catch(() => {});
      await wait(page, (k) => window[k].state().settled === true, key, 20000).catch(() => {});
      await pause(400);
    }
    cands2 = spaced(await grabCands());
    for (const B of cands2) {
      if (B.id === A.id) continue;
      if (Math.hypot(B.x - ax, B.yHead - ay) < 90) continue;
      const bx = B.x, by = B.yHead;
      let okB = false, hoverIdSeen = null, pointingSeen = false, attemptsB = 0, activeBeforeClick = await page.evaluate((k) => window[k].state().activeId, key);
      if (activeBeforeClick === B.id) continue;
      for (let attempt = 1; attempt <= 4 && !okB; attempt++) {
        attemptsB = attempt;
        await page.mouse.move(bx - 3, by - 2); await pause(120);
        await page.mouse.move(bx, by); await pause(180);
        const hv = await page.evaluate((k) => ({ hoverId: window[k].state().hoverId, pointing: document.getElementById('gl').classList.contains('pointing') }), key);
        hoverIdSeen = hv.hoverId; pointingSeen = hv.pointing;
        activeBeforeClick = await page.evaluate((k) => window[k].state().activeId, key);
        await page.mouse.click(bx, by);
        await wait(page, ({ k, id }) => window[k].state().activeId === id, { k: key, id: B.id }, 2500).then(() => true).catch(() => false);
        const nowB = await page.evaluate((k) => window[k].state().activeId, key);
        if (nowB === B.id) okB = true; else if (nowB !== activeBeforeClick) break;
        await pause(150);
      }
      if (!okB) continue;
      pickB = { id: B.id, hoverId: hoverIdSeen, hoverPointing: pointingSeen, activeBeforeClick, activeAfterClick: B.id, clickHandled: true, attempts: attemptsB, point: { x: bx, y: by } };
      break;
    }
    if (pickB) break;
  }
  report.checks.pinHoverClick = { first: pickA, second: pickB, candidatesAfterRefocus: cands2.map((c) => c.id), activeBeforeIsOther: !!(pickB && pickB.activeBeforeClick !== pickB.id) };
  if (!pickA || !pickB) fail('未能找到可真实悬停并点击命中的可见针柱（cands=' + cands.length + '，refocus=' + cands2.length + '）');
  else {
    if (pickA.hoverId !== pickA.id) fail('首站悬停未触发 hover 状态（hoverId=' + pickA.hoverId + '）');
    if (pickB.hoverId !== pickB.id || !pickB.hoverPointing) fail('鼠标悬停针柱未触发 hover 状态（hoverId=' + pickB.hoverId + ' pointing=' + pickB.hoverPointing + '）');
    if (pickB.activeBeforeClick === pickB.id) fail('点击前 activeId 已等于目标站，不能证明真实点击拾取（' + pickB.id + '）');
    if (pickB.activeAfterClick !== pickB.id) fail('真实鼠标点击针柱未命中目标站（期望 ' + pickB.id + '，实际 ' + pickB.activeAfterClick + '）');
  }
  await page.screenshot({ path: path.join(out, 'picked.png') });
  await save();

  // ---------- H. iframe 子框架真实交互 ----------
  console.log('检测 iframe 嵌入与子框架真实交互');
  await fs.writeFile(path.join(out, 'embed_test.html'), '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>安徽 3D 旅行导览地图 iframe 嵌入测试</title><body style="margin:0;background:#0a1420"><iframe id="f" src="' + url + '" title="安徽 3D 旅行导览地图" style="border:0;width:100%;height:760px"></iframe></body></html>');
  const framePage = await browser.newPage();
  await framePage.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await setupPage(framePage, 'iframe');
  await framePage.goto(pathToFileURL(path.join(out, 'embed_test.html')).href, { waitUntil: 'domcontentloaded', timeout: 120000 });
  const child = framePage.frames().find((f) => f.url() === url);
  if (!child) fail('iframe 子框架不存在或未加载成品');
  else {
    await wait(child, (k) => window[k] && window[k].ready === true, key, 120000);
    const idF = report.ids[3];
    await child.click('#panel [data-tab="list"]');
    await child.click('#view-list .item[data-id="' + idF + '"]');
    await wait(child, ({ k, id }) => window[k].state().activeId === id, { k: key, id: idF }, 30000);
    await wait(child, () => document.querySelector('#ph-img') && document.querySelector('#ph-img').complete && document.querySelector('#ph-img').naturalWidth >= 400, null, 30000);
    report.checks.iframe = await child.evaluate((k) => ({ ready: window[k].ready, station: window[k].state().activeId, canvasWidth: document.getElementById('gl').clientWidth, canvasHeight: document.getElementById('gl').clientHeight, photo: document.querySelector('#ph-img').naturalWidth, listCount: document.querySelectorAll('#view-list .item').length }), key);
    report.checks.iframe.expected = idF;
    if (report.checks.iframe.station !== idF) fail('iframe 内真实列表点击未选中目标站 ' + idF);
    if (!(report.checks.iframe.canvasWidth >= 800)) fail('iframe 内画布宽度不足：' + report.checks.iframe.canvasWidth);
    if (!(report.checks.iframe.photo >= 400)) fail('iframe 内照片未解码到 naturalWidth>=400');
    if (report.checks.iframe.listCount !== 20) fail('iframe 内列表站点数不是 20');
    await child.evaluate((k) => window[k].setAnim(false), key);
  }
  await framePage.screenshot({ path: path.join(out, 'iframe.png') });
  await framePage.close();

  // ---------- I. 390px 移动端真实触控 ----------
  console.log('检测 390px 移动端真实触控选站与无横向溢出');
  const mobile = await browser.newPage();
  await mobile.setViewport({ width: 390, height: 844, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  await setupPage(mobile, 'mobile');
  await mobile.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await wait(mobile, (k) => window[k] && window[k].ready === true, key, 120000);
  await wait(mobile, () => document.querySelector('#ph-img') && document.querySelector('#ph-img').complete && document.querySelector('#ph-img').naturalWidth >= 400, null, 30000);
  const idM = report.ids[1];
  await mobile.tap('#panel [data-tab="list"]');
  await pause(350);
  await mobile.tap('#view-list .item[data-id="' + idM + '"]');
  await wait(mobile, ({ k, id }) => window[k].state().activeId === id, { k: key, id: idM }, 30000);
  await wait(mobile, () => document.querySelector('#ph-img') && document.querySelector('#ph-img').complete && document.querySelector('#ph-img').naturalWidth >= 400, null, 30000);
  report.checks.mobile = await mobile.evaluate((k) => ({
    innerWidth: window.innerWidth, docScrollWidth: document.documentElement.scrollWidth, bodyScrollWidth: document.body.scrollWidth,
    canvasWidth: document.getElementById('gl').clientWidth, photo: document.querySelector('#ph-img').naturalWidth,
    active: window[k].state().activeId, expected: window[k].stops[1].id, touchPoints: navigator.maxTouchPoints, listCount: document.querySelectorAll('#view-list .item').length
  }), key);
  if (report.checks.mobile.docScrollWidth > 390 || report.checks.mobile.bodyScrollWidth > 390) fail('390px 视口出现横向溢出：doc=' + report.checks.mobile.docScrollWidth + ' body=' + report.checks.mobile.bodyScrollWidth);
  if (report.checks.mobile.active !== idM) fail('390px 触控选站失败（期望 ' + idM + '，实际 ' + report.checks.mobile.active + '）');
  if (!(report.checks.mobile.photo >= 400)) fail('390px 视口照片未解码到 naturalWidth>=400');
  if (!(report.checks.mobile.touchPoints >= 1)) fail('移动端未启用触控环境');
  await mobile.screenshot({ path: path.join(out, 'mobile.png') });
  await mobile.close();
  await page.close();
  mainPage = null;

  // ---------- J. 网络、错误与 SHA 绑定 ----------
  report.checks.noNetworkRequests = report.denied.length === 0;
  report.checks.jsErrors = report.errors.length === 0;
  if (report.denied.length) fail('运行时存在外部 HTTP/HTTPS 请求：' + report.denied.join(' | '));
  if (report.errors.length) fail('浏览器捕获脚本或控制台错误：' + report.errors.join(' | '));
  report.sha256End = await sha256(target);
  report.shaMatch = report.sha256 === report.sha256End;
  if (!report.shaMatch) fail('验收开始与结束的成品 SHA-256 不一致');
  const endStat = await fs.stat(target);
  report.checks.finalFile = { sha256: report.sha256, sha256End: report.sha256End, bytes: endStat.size, sameSize: endStat.size === report.bytes };
  if (endStat.size !== report.bytes) fail('验收前后成品字节数不一致');
  report.pass = report.issues.length === 0 && report.stations.length === 20 && report.shaMatch && report.denied.length === 0 && report.errors.length === 0;
} catch (error) {
  report.errors.push(error.stack || error.message);
  fail('验收中止：' + error.message);
  report.pass = false;
  try { report.sha256End = await sha256(target); report.shaMatch = report.sha256 === report.sha256End; } catch (_) {}
  await save();
  if (browser) await browser.close().catch(() => {});
  console.log(JSON.stringify({ pass: false, issues: report.issues, errors: report.errors }, null, 2));
  process.exit(1);
}
await save();
if (browser) await browser.close().catch(() => {});
console.log(JSON.stringify({ pass: report.pass, sha256: report.sha256, shaMatch: report.shaMatch, stations: report.stations.length, denied: report.denied.length, errors: report.errors, issues: report.issues, checks: Object.keys(report.checks) }, null, 2));
process.exitCode = report.pass ? 0 : 1;
