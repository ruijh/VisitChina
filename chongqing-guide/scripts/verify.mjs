// 重庆 3D 旅行导览地图 —— 真实 Chrome (Puppeteer) 全量验收
// 运行: node scripts/verify.mjs （要求 dist/chongqing-3d-travel-map.html 已构建）
// 所有路径/数据/断言均限定 chongqing-guide 本目录；冻结像素差分使用 sharp 逐像素比较。
import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';
import sharp from 'sharp';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
if (path.basename(root) !== 'chongqing-guide') throw new Error('此脚本只能运行在 chongqing-guide 独立目录');
const target = path.join(root, 'dist', 'chongqing-3d-travel-map.html');
const url = pathToFileURL(target).href;
const out = path.join(root, 'verify');
const shots = path.join(out, 'shots');
const history = path.join(out, 'failed-history');
const reportPath = path.join(out, 'report.json');
const summaryPath = path.join(out, 'verification-summary.json');
const key = '__chongqingMap';
const dataset = '__CHONGQING_DATA__';
const EXE = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const CHROME_ARGS = ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'];
const freezeCam = { target: { x: 0, y: 0.6, z: 2 }, dist: 120, theta: -0.3, phi: 0.9 };
const stamp = new Date().toISOString().replace(/[:.]/g, '-');

const sha256 = async (file) => crypto.createHash('sha256').update(await fs.readFile(file)).digest('hex');
const wait = (page, fn, arg = null, timeout = 90000) => page.waitForFunction(fn, { timeout, polling: 150 }, arg);
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const fail = (m) => { report.issues.push(m); console.error('ISSUE ' + m); };

const report = {
  schema: 'chongqing-full-verify-v1',
  province: 'chongqing',
  target, targetUrl: url,
  startedAt: new Date().toISOString(), finishedAt: null,
  sha256: null, sha256Start: null, sha256End: null, sha256Match: false,
  bytes: 0, endBytes: 0,
  previousReports: [],
  chrome: null,
  checks: {}, dataChecks: {}, data: {},
  tour: {}, freeze: {}, controls: {},
  pinPicks: [], stations: [], iframe: {}, mobile: {},
  screenshots: {},
  externalRequests: [], denied: [], failedRequests: [], errors: [], issues: [],
  unconfirmedLicenses: [],
  pass: false,
};
let browser;
let failedArchived = false;

function buildSummary() {
  const stationPassed = report.stations.filter((s) => Object.values(s.checks || {}).every(Boolean)).length;
  return {
    pass: report.pass, province: 'chongqing', phase: report.phase, updatedAt: report.updatedAt,
    target: report.target, bytes: report.bytes, endBytes: report.endBytes,
    sha256: report.sha256End || report.sha256, sha256Start: report.sha256Start, sha256End: report.sha256End, sha256Match: report.sha256Match,
    startedAt: report.startedAt, finishedAt: report.finishedAt || null,
    stations: report.stations.length, stationsPassed: stationPassed,
    pinPicksTested: report.pinPicks.length,
    pinPicksHit: report.pinPicks.filter((p) => p.hit).length,
    checks: report.checks, issues: report.issues, errors: report.errors,
    externalRequests: report.externalRequests.length, failedRequests: report.failedRequests.length,
    unconfirmedLicenses: report.unconfirmedLicenses,
    report: path.relative(root, reportPath),
  };
}

async function save() {
  report.updatedAt = new Date().toISOString();
  await fs.mkdir(out, { recursive: true });
  const temp = reportPath + '.next';
  await fs.writeFile(temp, JSON.stringify(report, null, 2), 'utf8');
  await fs.rename(temp, reportPath);
  const tmp2 = summaryPath + '.next';
  await fs.writeFile(tmp2, JSON.stringify(buildSummary(), null, 2), 'utf8');
  await fs.rename(tmp2, summaryPath);
}

async function archiveFailure() {
  if (failedArchived) return;
  failedArchived = true;
  await fs.mkdir(history, { recursive: true });
  await fs.writeFile(path.join(history, 'report-FAILED-' + stamp + '.json'), JSON.stringify(report, null, 2), 'utf8');
  await fs.writeFile(path.join(history, 'summary-FAILED-' + stamp + '.json'), JSON.stringify(buildSummary(), null, 2), 'utf8');
}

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
    if (/^https?:/i.test(req.url())) {
      report.externalRequests.push('[' + tag + '] ' + req.url());
      report.denied.push('[' + tag + '] ' + req.url());
      req.abort().catch(() => {});
    } else req.continue().catch(() => {});
  });
  page.on('requestfailed', (req) => {
    if (/^https?:/i.test(req.url())) return; // 外部请求已记录在 externalRequests
    const f = req.failure();
    report.failedRequests.push('[' + tag + '] ' + req.url() + ' ' + ((f && f.errorText) || ''));
  });
}

async function pixelDiff(fa, fb) {
  const A = await sharp(fa).raw().toBuffer({ resolveWithObject: true });
  const B = await sharp(fb).raw().toBuffer({ resolveWithObject: true });
  if (A.info.width !== B.info.width || A.info.height !== B.info.height || A.info.channels !== B.info.channels) {
    return { error: 'size-or-channel-mismatch', a: A.info, b: B.info, changed: -1 };
  }
  const ch = A.info.channels;
  let changed = 0, changedOver30 = 0, maxChannelDelta = 0, maxSumDelta = 0, sumDelta = 0;
  const totalPixels = A.info.width * A.info.height;
  for (let i = 0; i < A.data.length; i += ch) {
    const d0 = Math.abs(A.data[i] - B.data[i]);
    const d1 = Math.abs(A.data[i + 1] - B.data[i + 1]);
    const d2 = Math.abs(A.data[i + 2] - B.data[i + 2]);
    const ds = d0 + d1 + d2;
    if (ds > 0) {
      changed++; sumDelta += ds;
      const md = Math.max(d0, d1, d2);
      if (md > maxChannelDelta) maxChannelDelta = md;
      if (ds > maxSumDelta) maxSumDelta = ds;
      if (ds > 30) changedOver30++;
    }
  }
  return { width: A.info.width, height: A.info.height, channels: ch, totalPixels, changed, changedOverThreshold30: changedOver30, maxChannelDelta, maxSumDelta, meanDeltaOverChanged: changed ? +(sumDelta / changed).toFixed(4) : 0 };
}

async function shot(page, name) {
  const file = path.join(shots, name);
  if (/\.jpe?g$/i.test(name)) await page.screenshot({ path: file, type: 'jpeg', quality: 88 });
  else await page.screenshot({ path: file, type: 'png' });
  report.screenshots[name] = path.relative(root, file);
}

let st;
try {
  await fs.mkdir(out, { recursive: true });
  await fs.mkdir(shots, { recursive: true });
  await fs.mkdir(history, { recursive: true });
  // 旧报告（含通过/失败报告）一律先归档到 verify/failed-history，成功运行也不会抹掉失败历史
  for (const name of ['report.json', 'verification-summary.json']) {
    try {
      const prev = await fs.readFile(path.join(out, name), 'utf8');
      const dest = path.join(history, name.replace('.json', '') + '-' + stamp + '.json');
      await fs.writeFile(dest, prev, 'utf8');
      report.previousReports.push(path.relative(root, dest));
    } catch (_) { /* 首次运行没有旧报告 */ }
  }

  try { st = await fs.stat(target); } catch (_) { fail('正式成品不存在：' + target); throw new Error('target missing'); }
  if (!st.size) { fail('正式成品为空文件'); throw new Error('target empty'); }
  report.sha256Start = await sha256(target);
  report.sha256 = report.sha256Start;
  report.bytes = st.size;
  console.log('打开离线成品', target, 'bytes=' + st.size, 'sha256=' + report.sha256Start);

  browser = await puppeteer.launch({ executablePath: EXE, headless: true, timeout: 90000, args: CHROME_ARGS });
  report.chrome = await browser.version();
  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await setupPage(page, 'main');
  report.phase = 'loading';
  await save();
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await wait(page, (k) => window[k] && window[k].ready === true, key, 120000);

  // ---------- A. 数据、内联、许可与页面说明核查 ----------
  console.log('A. 数据与许可核查');
  const data = await page.evaluate((D, k) => {
    const raw = window[D];
    const app = window[k];
    const txt = (sel) => { const el = document.querySelector(sel); return el ? el.textContent : ''; };
    return {
      ids: raw.attractions.map((a) => a.id),
      names: raw.attractions.map((a) => a.name),
      order: raw.order.slice(),
      stops: app.stops.map((s) => ({ id: s.id, name: s.name, tier: s.tier })),
      tiers: raw.tiers,
      assetPrefixes: Object.fromEntries(Object.entries(raw.assets || {}).map(([n, v]) => [n, String(v).slice(0, 22)])),
      inlineAssets: Object.values(raw.assets || {}).every((v) => typeof v === 'string' && v.startsWith('data:image/')),
      credits: txt('#credits'),
      externalSrc: Array.from(document.querySelectorAll('script[src],link[rel="stylesheet"][href],img[src^="http"],iframe[src^="http"],source[src^="http"],audio[src^="http"],video[src^="http"]')).map((el) => el.outerHTML.slice(0, 140)),
      attractions: raw.attractions.map((a) => ({
        id: a.id, name: a.name, tier: a.tier, objectKind: a.objectKind, kindLabel: a.kindLabel, city: a.city, county: a.county, district: a.district,
        lat: a.lat, lng: a.lng, precisePoint: a.precisePoint,
        coordSource: a.coordSource, coordOsmUrl: a.coordOsmUrl, coordNotes: a.coordNotes, coordNote: a.coordNote, booking: a.booking, level: a.level, summary: a.summary,
        highlights: a.highlights, tips: a.tips, practical: a.practical, sources: a.sources,
        photo: {
          file: a.photo.file, w: a.photo.w, h: a.photo.h, sourceWidth: a.photo.sourceWidth, sourceHeight: a.photo.sourceHeight,
          title: a.photo.title, caption: a.photo.caption, artist: a.photo.artist, author: a.photo.author, license: a.photo.license,
          licenseUrl: a.photo.licenseUrl, page: a.photo.page, sourcePage: a.photo.sourcePage, url: a.photo.url,
          licenseUnconfirmed: a.photo.licenseUnconfirmed, licenseWarning: a.photo.licenseWarning, usageConfirmed: a.photo.usageConfirmed,
          checked: a.photo.checked, checkedScope: a.photo.checkedScope, sha256: a.photo.sha256, desc: a.photo.desc, note: a.photo.note,
          inlineJpeg: String(a.photo.src || '').startsWith('data:image/jpeg;base64,'), srcPrefix: String(a.photo.src || '').slice(0, 30), srcLength: String(a.photo.src || '').length,
        },
      })),
    };
  }, dataset, key);

  const atts = data.attractions;
  const isHttpUrl = (u) => typeof u === 'string' && (u.startsWith('http://') || u.startsWith('https://')) && !/[ ]/.test(u);
  const isOpenLicense = (lic) => /^(CC0|CC BY|CC BY-SA|CC BY-NC|CC BY-NC-SA|CC BY-ND|PD|Public domain)/i.test(String(lic || '').trim());
  const hasLicWarn = (a) => a.photo.usageConfirmed === false || a.photo.licenseUnconfirmed === true || String(a.photo.licenseWarning || '').trim() !== '';
  const noteText = (a) => [a.coordNotes, a.coordNote].filter(Boolean).join(' ');
  const dynRef = (t) => /参考/.test(String(t || '')) || /以官方[^。；]{0,20}为准/.test(String(t || ''));
  const uniq = (arr) => new Set((arr || []).map((s) => String(s).trim()).filter(Boolean)).size;
  const unconfirmed = atts.filter(hasLicWarn).map((a) => a.id);
  report.unconfirmedLicenses = unconfirmed;
  const kindsByCategory = {
    architecture: atts.filter((a) => /建筑|吊脚楼|索道|广场/.test(a.objectKind)).map((a) => a.id),
    relic: atts.filter((a) => /革命|遗址|纪念/.test(a.objectKind)).map((a) => a.id),
    oldTown: atts.filter((a) => /古镇|古城/.test(a.objectKind)).map((a) => a.id),
    largeScenic: atts.filter((a) => a.precisePoint === false).map((a) => a.id),
  };
  report.data = {
    ids: data.ids, names: data.names, order: data.order, stops: data.stops, tiers: data.tiers,
    assetPrefixes: data.assetPrefixes, credits: data.credits, externalSrc: data.externalSrc,
    attractions: atts.map((a) => ({
      id: a.id, name: a.name, tier: a.tier, objectKind: a.objectKind, city: a.city, county: a.county, district: a.district,
      lat: a.lat, lng: a.lng, precisePoint: a.precisePoint,
      coordSource: a.coordSource, coordOsmUrl: a.coordOsmUrl, coordNotes: a.coordNotes, booking: a.booking, level: a.level,
      highlights: a.highlights, tips: a.tips, practical: a.practical, sources: a.sources,
      photo: {
        file: a.photo.file, w: a.photo.w, h: a.photo.h, title: a.photo.title, caption: a.photo.caption, artist: a.photo.artist, license: a.photo.license,
        licenseUrl: a.photo.licenseUrl, page: a.photo.page, sourcePage: a.photo.sourcePage, url: a.photo.url,
        licenseUnconfirmed: a.photo.licenseUnconfirmed, licenseWarning: a.photo.licenseWarning, usageConfirmed: a.photo.usageConfirmed,
        checked: a.photo.checked, checkedScope: a.photo.checkedScope, sha256: a.photo.sha256, inlineJpeg: a.photo.inlineJpeg, srcPrefix: a.photo.srcPrefix, srcLength: a.photo.srcLength,
      },
    })),
  };
  report.ids = data.stops.map((s) => s.id);
  report.dataChecks = {
    stationCount20: atts.length === 20 && new Set(atts.map((a) => a.id)).size === 20,
    orderMatchesStops: data.order.length === 20 && new Set(data.order).size === 20 && JSON.stringify(data.order) === JSON.stringify(report.ids),
    orderFirstLast: [data.order[0], data.order[data.order.length - 1]],
    inlineAssets: data.inlineAssets,
    assetPrefixes: data.assetPrefixes,
    inlinePhotos: atts.every((a) => a.photo.inlineJpeg && a.photo.srcLength > 1000),
    externalSrcCount: data.externalSrc.length,
    creditsDisclaimer: /以官方当日公告为准/.test(data.credits) && /动态信息提示/.test(data.credits) && /参考口径/.test(data.credits),
    creditsLicenseNote: /不等于分发授权/.test(data.credits) && /核验/.test(data.credits) && /照片/.test(data.credits),
    allCheckedTrue: atts.every((a) => a.photo.checked === true),
    photoMetaComplete: atts.every((a) => {
      const p = a.photo;
      return !!p.title && !!p.caption && !!p.artist && !!p.license && isHttpUrl(p.page) && isHttpUrl(p.sourcePage) && isHttpUrl(p.licenseUrl) && isHttpUrl(p.url)
        && Number(p.w) >= 400 && Number(p.h) >= 300 && /^[0-9a-fA-F]{64}$/.test(String(p.sha256 || '')) && !!p.checkedScope && p.checkedScope.includes('不等于');
    }),
    licenseConsistent: atts.every((a) => (a.photo.usageConfirmed === true && a.photo.licenseUnconfirmed === false && !String(a.photo.licenseWarning || '').trim()) || hasLicWarn(a)),
    openLicensesOnly: atts.every((a) => isOpenLicense(a.photo.license)),
    licenseList: [...new Set(atts.map((a) => a.photo.license))],
    unconfirmedLicenses: unconfirmed,
    contentComplete: atts.every((a) => (a.highlights || []).length >= 5 && uniq(a.highlights) >= 5 && (a.tips || []).length >= 3 && uniq(a.tips) >= 3 && String(a.summary || '').trim().length >= 10),
    fieldsComplete: atts.every((a) => ['coordSource', 'coordNotes', 'objectKind', 'booking', 'summary', 'city'].every((f) => String(a[f] || '').trim().length > 0) && String(a.district || a.county || '').trim().length > 0 && Number.isFinite(a.lat) && Number.isFinite(a.lng) && isHttpUrl(a.coordOsmUrl)),
    practicalSix: atts.every((a) => ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'].every((f) => String((a.practical || {})[f] || '').trim().length > 0)),
    dynamicInfoDisclaimed: atts.every((a) => dynRef(a.practical.ticket) && dynRef(a.practical.hours) && dynRef(a.practical.booking)),
    dynamicFieldsMissingRef: atts.filter((a) => !(dynRef(a.practical.ticket) && dynRef(a.practical.hours) && dynRef(a.practical.booking))).map((a) => a.id),
    sourcesAllHttp: atts.every((a) => Array.isArray(a.sources) && a.sources.length >= 1 && a.sources.every((u) => isHttpUrl(u))),
    osmLinksAllHttp: atts.every((a) => isHttpUrl(a.coordOsmUrl)),
    objectKindDistinct: new Set(atts.map((a) => a.objectKind)).size,
    objectKindCategories: kindsByCategory,
    largeScenicNoPreciseEntrance: kindsByCategory.largeScenic.length >= 3 && kindsByCategory.largeScenic.every((id) => {
      const a = atts.find((x) => x.id === id);
      const t = noteText(a);
      const kind = String(a.objectKind || '') + ' ' + t;
      return /非精确入口|并非|不是|不宣称|不作为/.test(kind) && /入口|票口|码头|检票|游客中心|山门|售票|换乘|导航/.test(t) && /非精确入口/.test(kind);
    }),
    photoDimRange: { minW: Math.min(...atts.map((a) => Number(a.photo.w))), maxW: Math.max(...atts.map((a) => Number(a.photo.w))), minH: Math.min(...atts.map((a) => Number(a.photo.h))), maxH: Math.max(...atts.map((a) => Number(a.photo.h))) },
    largeScenicNotes: kindsByCategory.largeScenic.map((id) => {
      const a = atts.find((x) => x.id === id);
      return { id, objectKind: a.objectKind, note: String(a.coordNotes || '').slice(0, 140) };
    }),
  };
  const dc = report.dataChecks;
  if (!dc.stationCount20) fail('20 站数量或 id 唯一性不合格');
  if (!dc.orderMatchesStops) fail('order 与 stops 顺序/数量不一致');
  if (!dc.inlineAssets || !dc.inlinePhotos) fail('存在未内联的素材或照片');
  if (dc.externalSrcCount !== 0) fail('HTML 中存在外部 src/href 资源：' + data.externalSrc.join(' | '));
  if (!dc.creditsDisclaimer) fail('页面 credits 缺少动态信息“参考/以官方当日公告为准”说明');
  if (!dc.creditsLicenseNote) fail('页面 credits 缺少照片核验/不等同分发授权说明');
  if (!dc.allCheckedTrue) fail('存在未核验（checked !== true）的照片');
  if (!dc.photoMetaComplete) fail('照片元数据（作者/来源/许可/尺寸/sha256/核验范围）不完整');
  if (!dc.licenseConsistent) fail('照片 usageConfirmed 与 licenseWarning/licenseUnconfirmed 组合不一致');
  if (!dc.openLicensesOnly) fail('存在非开放许可照片：' + dc.licenseList.join(','));
  if (!dc.contentComplete) fail('存在看点(<5/重复)、贴士(<3)或摘要不完整的站点');
  if (!dc.fieldsComplete) fail('存在坐标来源/对象类型/预约/摘要/坐标链接缺失的站点');
  if (!dc.practicalSix) fail('存在 practical 六项不完整的站点');
  if (!dc.dynamicInfoDisclaimed) fail('动态票价/时间/预约未写“参考/以官方…为准”：' + dc.dynamicFieldsMissingRef.join(','));
  if (!dc.sourcesAllHttp) fail('存在 sources 非 http(s) 的站点');
  if (dc.objectKindDistinct < 8 || kindsByCategory.architecture.length < 3 || kindsByCategory.relic.length < 2 || kindsByCategory.oldTown.length < 2 || kindsByCategory.largeScenic.length < 3) fail('objectKind 对建筑/红色遗址/古镇/大范围景区的区分不足');
  if (!dc.largeScenicNoPreciseEntrance) fail('大范围景区代表点说明未声明非精确入口/码头/游客中心');
  report.phase = 'A-data';
  console.log('  数据核查：', JSON.stringify({ stations: atts.length, unconfirmed, licenses: dc.licenseList, kinds: dc.objectKindDistinct, largeScenic: kindsByCategory.largeScenic.length }));

  const pinInfo = await page.evaluate((k) => window[k].stops.map((s) => {
    const p = window[k].pin(s.id);
    return { id: s.id, tier: s.tier, height: p.height, radius: p.radius, color: p.ringColor };
  }), key);
  report.checks.pinHeights = pinInfo;
  const tierHeights = {};
  for (const x of pinInfo) tierHeights[x.tier] = Math.max(tierHeights[x.tier] || 0, x.height);
  const tierColorOk = pinInfo.every((x) => x.color.toLowerCase() === String(data.tiers[x.tier].color).toLowerCase());
  const heightOrderOk = tierHeights.S > tierHeights.A && tierHeights.A > tierHeights.B;
  report.checks.pinTiers = { tierHeights, tierColorOk, heightOrderOk };
  if (!tierColorOk) fail('图钉颜色与等级配置不一致');
  if (!heightOrderOk) fail('图钉高度未按 S>A>B 分级：' + JSON.stringify(tierHeights));

  await wait(page, () => { const i = document.querySelector('#ph-img'); return !!i && i.complete && i.naturalWidth >= 400; }, null, 60000);
  await shot(page, 'overview.png');

  // ---------- B. 自动导览推进 + 暂停冻结 + 恢复 ----------
  console.log('B. 自动导览推进 / 暂停冻结 / 恢复');
  const tour0 = await page.evaluate((k) => window[k].state().tour, key);
  await page.click('#t-play');
  await wait(page, (k) => window[k].state().tour.on === true, key, 15000);
  await wait(page, (k) => window[k].state().tour.index >= 1, key, 120000);
  const adv = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId, secondId: window[k].stops[1].id, btn: document.getElementById('t-play').textContent }), key);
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
  const pausedFrozen = pausedAfter.tour.paused === true && pausedAfter.tour.t === pausedBefore.tour.t && pausedAfter.tour.phase === pausedBefore.tour.phase && pausedAfter.activeId === pausedBefore.activeId && pausedAfter.tour.index === pausedBefore.tour.index;
  report.tour.auto = {
    initial: tour0, advanced: adv.tour, activeMatchesSecond: adv.activeId === adv.secondId,
    paused: { before: pausedBefore, after: pausedAfter, frozen: pausedFrozen }, resumed,
    resetStopsTour: await page.evaluate((k) => window[k].state().tour.on === false, key),
  };
  report.checks.autoTour = report.tour.auto;
  if (!(adv.tour.on === true && adv.tour.index >= 1)) fail('自动导览未推进到下一站');
  if (adv.activeId !== adv.secondId) fail('导览推进后激活站不是下一站（期望 ' + adv.secondId + '，实际 ' + adv.activeId + '）');
  if (!pausedFrozen) fail('暂停后导览计时/阶段/激活站未冻结');
  if (!(resumed.on === true && resumed.paused === false)) fail('暂停后未恢复导览');
  await save();

  // ---------- C. 20 站真实列表点击 + 字段/照片/署名/内容 ----------
  console.log('C. 逐站真实列表点击', report.ids.length, '站');
  for (let i = 0; i < report.ids.length; i++) {
    const id = report.ids[i];
    console.log('  站点', i + 1, '/', report.ids.length, id);
    await page.click('#panel [data-tab="list"]');
    await page.click('#view-list .item[data-id="' + id + '"]');
    await wait(page, ({ k, id }) => window[k].state().activeId === id && window[k].pin(id) && window[k].pin(id).glow > 0.995, { k: key, id }, 60000);
    await wait(page, () => { const img = document.querySelector('#ph-img'); return !!img && img.complete && img.naturalWidth >= 400; }, null, 60000);
    const row = await page.evaluate(({ k, D, id }) => {
      const app = window[k], a = window[D].attractions.find((x) => x.id === id), pin = app.pin(id), xy = app.project(a.lng, a.lat);
      const img = document.querySelector('#ph-img');
      const capEl = document.querySelector('#view-detail figcaption');
      const cap = capEl ? capEl.textContent : '';
      const links = capEl ? Array.from(capEl.querySelectorAll('a[href]')).map((el) => ({ cls: el.className, href: el.getAttribute('href'), text: el.textContent })) : [];
      const warnEl = document.querySelector('#view-detail .license-warn');
      const noteEl = document.querySelector('#view-detail .license-note');
      const objEl = document.querySelector('#view-detail .objkind');
      const repEl = document.querySelector('#view-detail .rep-note');
      const dynEl = document.querySelector('#view-detail .dyn-note');
      const headEls = Array.from(document.querySelectorAll('#view-detail .head .level')).map((e) => e.textContent);
      const locEl = document.querySelector('#view-detail .loc');
      const hl = a.highlights || [], tp = a.tips || [];
      const warnExpected = a.photo.usageConfirmed === false || a.photo.licenseUnconfirmed === true || String(a.photo.licenseWarning || '').trim() !== '';
      const apiPhoto = app.photo();
      return {
        id, name: a.name, expected: app.stops.find((x) => x.id === id).name,
        title: document.querySelector('#view-detail h2') ? document.querySelector('#view-detail h2').textContent : '',
        active: app.state().activeId,
        pin: { x: pin.x, z: pin.z, glow: pin.glow, light: pin.emissive, halo: pin.haloOpacity, beam: pin.beam, activeLabel: pin.labelOn, ringColor: pin.ringColor, height: pin.height, tier: pin.tier, tierColor: window[D].tiers[a.tier].color },
        xy: xy,
        image: { width: img ? img.naturalWidth : 0, height: img ? img.naturalHeight : 0, complete: !!img && img.complete, inlineJpeg: !!img && String(img.currentSrc || img.src || '').startsWith('data:image/jpeg;base64,') },
        caption: cap.slice(0, 1400),
        captionLinks: links,
        captionChecks: {
          author: cap.includes('作者：' + (a.photo.artist || '')),
          license: warnExpected ? /许可：/.test(cap) : cap.includes('许可：' + a.photo.license),
          licenseLink: links.some((l) => /lic-link/.test(l.cls) && l.href === a.photo.licenseUrl),
          pageLink: links.some((l) => /src-link/.test(l.cls) && l.href === a.photo.page),
          sourceWord: cap.includes('图片来源'),
          title: cap.includes(a.photo.title),
          noWarnWhenConfirmed: warnExpected ? true : !cap.includes('未确认开放许可'),
        },
        fields: {
          coordSource: a.coordSource, coordNotes: a.coordNotes, objectKind: a.objectKind, booking: a.booking, summary: a.summary, city: a.city, district: a.district, county: a.county,
          precisePoint: a.precisePoint, lat: a.lat, lng: a.lng,
          photo: { w: a.photo.w, h: a.photo.h, page: a.photo.page, artist: a.photo.artist, license: a.photo.license, title: a.photo.title, licenseUrl: a.photo.licenseUrl, usageConfirmed: a.photo.usageConfirmed, licenseUnconfirmed: a.photo.licenseUnconfirmed, licenseWarning: String(a.photo.licenseWarning || '').trim(), checked: a.photo.checked, checkedScope: a.photo.checkedScope },
          highlightsApi: hl.length, highlightsDistinct: new Set(hl.map((s) => String(s).trim())).size,
          tipsApi: tp.length, tipsDistinct: new Set(tp.map((s) => String(s).trim())).size,
          practical: a.practical, practicalAll: ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'].every((kk) => String((a.practical || {})[kk] || '').trim().length > 0),
          sources: a.sources, sourcesOk: Array.isArray(a.sources) && a.sources.length >= 1 && a.sources.every((u) => u.startsWith('http://') || u.startsWith('https://')),
          licenseUnconfirmed: warnExpected,
        },
        dom: {
          highlightsLi: document.querySelectorAll('#view-detail .sec:not(.tips) li').length,
          tipsLi: document.querySelectorAll('#view-detail .sec.tips li').length,
          pracDt: document.querySelectorAll('#view-detail dl.prac dt').length,
          pracDd: document.querySelectorAll('#view-detail dl.prac dd').length,
          objText: objEl ? objEl.textContent : '',
          repText: repEl ? repEl.textContent : '',
          headLevels: headEls,
          dynText: dynEl ? dynEl.textContent : '',
          warnText: warnEl ? warnEl.textContent : '',
          noteText: noteEl ? noteEl.textContent : '',
          sourcesLinks: document.querySelectorAll('#view-detail .srcs a').length,
          listCount: document.querySelectorAll('#view-list .item').length,
          filterCount: document.querySelectorAll('#list-filter button').length,
          loc: locEl ? locEl.textContent : '',
          locHasCoords: !!locEl && locEl.textContent.includes(a.lat.toFixed(4)) && locEl.textContent.includes(a.lng.toFixed(4)) && locEl.textContent.includes('°N') && locEl.textContent.includes('°E'),
          apiPhoto: { hasImg: apiPhoto.hasImg, loaded: apiPhoto.loaded, w: apiPhoto.w, h: apiPhoto.h, caption: apiPhoto.caption, warn: apiPhoto.warn, scope: apiPhoto.scope, licenseUrl: apiPhoto.licenseUrl, sourcePage: apiPhoto.sourcePage },
        },
      };
    }, { k: key, D: dataset, id });
    const f = row.fields, d = row.dom, c = row.captionChecks;
    const warnExpected = f.licenseUnconfirmed;
    const checks = {
      title: row.title === row.expected,
      active: row.active === id,
      pinGroundMatch: Math.hypot(row.pin.x - row.xy.x, row.pin.z - row.xy.z) < 0.001,
      pinGlow: row.pin.glow > 0.995 && row.pin.light > 1.2 && row.pin.halo > 0.7 && row.pin.beam === true && row.pin.activeLabel === true,
      tierColor: row.pin.ringColor.toLowerCase() === String(row.pin.tierColor).toLowerCase(),
      photoDecoded: row.image.width >= 400 && row.image.height >= 300 && row.image.complete && row.image.inlineJpeg,
      photoDimsMatch: row.image.width === f.photo.w && row.image.height === f.photo.h,
      photoApi: d.apiPhoto.loaded && d.apiPhoto.w >= 400 && d.apiPhoto.licenseUrl === f.photo.licenseUrl && d.apiPhoto.sourcePage === f.photo.page && d.apiPhoto.scope.includes('核验范围') && d.apiPhoto.caption.includes('作者：') && (warnExpected ? d.apiPhoto.warn.length > 0 : d.apiPhoto.warn === ''),
      attribution: c.author && c.license && c.licenseLink && c.pageLink && c.sourceWord && c.title && c.noWarnWhenConfirmed,
      fieldsComplete: ['coordSource', 'coordNotes', 'objectKind', 'booking', 'summary', 'city'].every((kk) => String(f[kk] || '').trim().length > 0) && String(f.district || f.county || '').trim().length > 0 && Number.isFinite(f.lat) && Number.isFinite(f.lng),
      content: f.highlightsApi >= 5 && f.highlightsDistinct >= 5 && f.tipsApi >= 3 && f.tipsDistinct >= 3 && d.highlightsLi >= 5 && d.tipsLi >= 3,
      practical: f.practicalAll && d.pracDt >= 6 && d.pracDd >= 6,
      dynNote: d.dynText.includes('以官方当日公告为准') && d.dynText.includes('参考口径'),
      objkind: d.objText.includes('代表点类型：') && d.objText.includes(f.objectKind) && (f.precisePoint ? d.objText.includes('精确代表点') : (d.objText.includes('非精确入口') && d.objText.includes('不作米级导航承诺'))),
      coordNotesShown: d.repText.includes('代表点说明：') && d.repText.includes(f.coordNotes) && d.headLevels.some((t) => t.includes('坐标来源：') && t.includes(f.coordSource)) && d.headLevels.some((t) => t.includes('OSM 对象')),
      licenseNote: d.noteText.includes('核验状态：已核验') && d.noteText.includes('核验范围：') && d.noteText.includes(f.photo.checkedScope) && d.noteText.includes('不等于分发授权'),
      licenseWarn: warnExpected ? (d.warnText.includes('未确认开放许可') || d.warnText.includes(f.photo.licenseWarning)) : (d.warnText === '' && d.noteText.includes('已核验')),
      checkedTrue: f.photo.checked === true,
      openLicense: /^(CC0|CC BY|CC BY-SA|Public domain)/i.test(f.photo.license || ''),
      sources: (f.photo.page.startsWith('http://') || f.photo.page.startsWith('https://')) && f.sourcesOk && d.sourcesLinks === f.sources.length,
      listCount: d.listCount === 20 && d.filterCount === 4,
      loc: d.locHasCoords,
    };
    report.stations.push({ ...row, checks });
    const failed = Object.entries(checks).filter(([, ok]) => !ok).map(([n]) => n);
    if (failed.length) fail(id + ' 站点检查失败：' + failed.join(','));
    await shot(page, 'station_' + String(i).padStart(2, '0') + '_' + id + '.jpg');
  }
  await save();

  // ---------- D. 末站导览完成且不回首站 ----------
  console.log('D. 末站自动导览完成且不回首站');
  const lastId = report.ids[report.ids.length - 1];
  await page.click('#btn-reset');
  await wait(page, (k) => window[k].state().tour.on === false, key, 15000);
  await page.click('#panel [data-tab="list"]');
  await page.click('#view-list .item[data-id="' + lastId + '"]');
  await wait(page, ({ k, id }) => window[k].state().activeId === id && window[k].pin(id) && window[k].pin(id).glow > 0.995, { k: key, id: lastId }, 60000);
  await page.click('#t-play');
  await wait(page, (k) => window[k].state().tour.phase === 'done', key, 180000);
  const done1 = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId, btn: document.getElementById('t-play').textContent }), key);
  await pause(3000);
  const done2 = await page.evaluate((k) => ({ tour: window[k].state().tour, activeId: window[k].state().activeId, firstId: window[k].stops[0].id, lastId: window[k].stops[window[k].stops.length - 1].id, btn: document.getElementById('t-play').textContent }), key);
  const doneOk = done1.tour.on === false && done1.tour.paused === false && done1.tour.phase === 'done' && done1.tour.index === report.ids.length - 1 && done1.activeId === lastId
    && done2.tour.on === false && done2.tour.phase === 'done' && done2.tour.index === report.ids.length - 1 && done2.activeId === lastId && done2.activeId !== done2.firstId;
  report.tour.complete = { doneAt: done1, after3000ms: done2, noWrap: doneOk };
  report.checks.tourComplete = report.tour.complete;
  if (!doneOk) fail('末站导览结束后状态异常或回首站：' + JSON.stringify(report.tour.complete));
  await save();

  // ---------- E. 冻结画面逐像素差分（sharp） ----------
  console.log('E. 冻结画面逐像素差分');
  await page.evaluate(({ k, cam }) => { window[k].setAnim(false); window[k].setCamera(cam); }, { k: key, cam: freezeCam });
  await wait(page, (k) => window[k].state().settled === true, key, 30000);
  await wait(page, () => { const t = document.getElementById('toast'); return !t || !t.classList.contains('show'); }, null, 15000).catch(() => {});
  await pause(1000);
  const fa = path.join(shots, 'freeze_a.png'), fb = path.join(shots, 'freeze_b.png');
  await page.screenshot({ path: fa, type: 'png' });
  await pause(500);
  await page.screenshot({ path: fb, type: 'png' });
  report.screenshots['freeze_a.png'] = path.relative(root, fa);
  report.screenshots['freeze_b.png'] = path.relative(root, fb);
  const diff = await pixelDiff(fa, fb);
  const freezeState = await page.evaluate((k) => ({ settled: window[k].state().settled, cam: window[k].state().cam, appClass: document.getElementById('app').className }), key);
  report.freeze = { ...diff, stillState: freezeState, intervalMs: 500 };
  report.checks.frozenPixels = diff;
  if (!diff || diff.changed !== 0) fail('冻结画面存在变化像素：' + JSON.stringify(diff));
  await save();

  // ---------- F. 收起侧栏后真实鼠标平移/滚轮缩放/右键旋转 ----------
  console.log('F. 收起侧栏 + 真实鼠标平移/缩放/旋转');
  const canvasPoint = (pg) => pg.evaluate(() => {
    const c = document.getElementById('gl');
    const pts = [[430, 400], [480, 420], [540, 380], [300, 420], [600, 430], [360, 340], [500, 340], [420, 480]];
    for (const p of pts) if (p[0] > 0 && p[0] < innerWidth - 6 && p[1] > 0 && p[1] < innerHeight - 6 && document.elementFromPoint(p[0], p[1]) === c) return { x: p[0], y: p[1] };
    for (let y = 120; y < innerHeight - 100; y += 24) for (let x = 40; x < innerWidth - 40; x += 24) if (document.elementFromPoint(x, y) === c) return { x, y };
    return null;
  });
  await page.click('#btn-close');
  await wait(page, (k) => window[k].state().panelOpen === false, key, 15000);
  await wait(page, (k) => window[k].state().settled === true, key, 30000).catch(() => {});
  await pause(500);
  const before = await page.evaluate((k) => window[k].state(), key);
  const ptDrag = await canvasPoint(page);
  let panPoints = null;
  if (ptDrag) {
    panPoints = { from: ptDrag, to: { x: Math.min(1060, ptDrag.x + 150), y: Math.min(740, ptDrag.y + 55) } };
    await page.mouse.move(panPoints.from.x, panPoints.from.y);
    await page.mouse.down();
    await page.mouse.move(panPoints.to.x, panPoints.to.y, { steps: 10 });
    await page.mouse.up();
    await wait(page, ({ k, x, z }) => { const c = window[k].state().cam; return Math.hypot(c.target[0] - x, c.target[2] - z) >= 1; }, { k: key, x: before.cam.target[0], z: before.cam.target[2] }, 20000).catch(() => {});
    await wait(page, (k) => window[k].state().settled === true, key, 20000).catch(() => {});
    await pause(300);
  }
  const drag = await page.evaluate((k) => window[k].state(), key);
  const ptWheel = (await canvasPoint(page)) || ptDrag || { x: 480, y: 400 };
  await page.mouse.move(ptWheel.x, ptWheel.y);
  await page.mouse.wheel({ deltaY: -500 });
  await wait(page, ({ k, d }) => window[k].state().cam.dist < d, { k: key, d: drag.cam.dist }, 20000).catch(() => {});
  await wait(page, (k) => window[k].state().settled === true, key, 20000).catch(() => {});
  await pause(300);
  const zoom = await page.evaluate((k) => window[k].state(), key);
  const ptRot = (await canvasPoint(page)) || ptWheel;
  await page.mouse.move(ptRot.x, ptRot.y);
  await page.mouse.down({ button: 'right' });
  await page.mouse.move(Math.min(1060, ptRot.x + 120), Math.min(740, ptRot.y + 50), { steps: 10 });
  await page.mouse.up({ button: 'right' });
  await wait(page, ({ k, th }) => Math.abs(window[k].state().cam.theta - th) >= 0.02, { k: key, th: zoom.cam.theta }, 20000).catch(() => {});
  await wait(page, (k) => window[k].state().settled === true, key, 20000).catch(() => {});
  await pause(300);
  const rot = await page.evaluate((k) => window[k].state(), key);
  const panDist = Math.hypot(drag.cam.target[0] - before.cam.target[0], drag.cam.target[2] - before.cam.target[2]);
  const panOk = panDist >= 1, zoomOk = zoom.cam.dist < drag.cam.dist, rotateOk = Math.abs(rot.cam.theta - zoom.cam.theta) >= 0.02;
  report.controls = {
    collapsed: before.panelOpen === false,
    points: { drag: panPoints, wheel: ptWheel, rotate: ptRot },
    camBefore: before.cam, camAfterPan: drag.cam, camAfterZoom: zoom.cam, camAfterRotate: rot.cam,
    panDist: +panDist.toFixed(4), zoomBefore: drag.cam.dist, zoomAfter: zoom.cam.dist, rotationBefore: zoom.cam.theta, rotationAfter: rot.cam.theta,
    panOk, zoomOk, rotateOk,
  };
  report.checks.collapsedControls = report.controls;
  if (before.panelOpen !== false) fail('侧栏未收起');
  if (!panOk) fail('收起侧栏后真实鼠标拖动未平移地图（pan=' + panDist.toFixed(3) + '）');
  if (!zoomOk) fail('收起侧栏后真实滚轮未缩放地图（dist ' + drag.cam.dist + ' -> ' + zoom.cam.dist + '）');
  if (!rotateOk) fail('收起侧栏后真实右键拖动未旋转地图（theta ' + zoom.cam.theta + ' -> ' + rot.cam.theta + '）');
  await shot(page, 'collapsed.png');
  await page.click('#reopen');
  await wait(page, (k) => window[k].state().panelOpen === true, key, 15000);
  await wait(page, (k) => window[k].state().settled === true, key, 20000).catch(() => {});
  report.controls.reopen = await page.evaluate((k) => window[k].state().panelOpen, key);
  if (report.controls.reopen !== true) fail('侧栏未能通过 #reopen 重新展开');
  await save();

  // ---------- G. 可见针柱真实悬停 + 真实点击拾取（至少 2 站） ----------
  console.log('G. 可见针柱真实悬停与点击');
  const grabCands = () => page.evaluate((k) => {
    const app = window[k]; const canvas = document.getElementById('gl'); const out = [];
    for (const s of app.stops) {
      const p = app.pin(s.id);
      if (!p || !p.screen || !p.baseScreen) continue;
      const x = p.screen.x, yHead = p.screen.y, yMid = (p.screen.y + p.baseScreen.y) / 2, yBase = p.baseScreen.y;
      const inView = (px, py) => px > 24 && px < innerWidth - 24 && py > 24 && py < innerHeight - 96;
      const onCanvas = (px, py) => document.elementFromPoint(px, py) === canvas;
      if (inView(x, yHead) && inView(x, yMid) && onCanvas(x, yHead) && onCanvas(x, yMid) && onCanvas(x, yBase)) out.push({ id: s.id, x, yHead, yMid, yBase });
    }
    return out;
  }, key);
  const activeScreen = () => page.evaluate((k) => { const s = window[k].state().activeId; const p = s ? window[k].pin(s) : null; return p && p.screen ? { x: p.screen.x, y: p.screen.y } : null; }, key);
  const spacedCands = (list, min = 44) => list.filter((a) => list.every((b) => b.id === a.id || Math.hypot(b.x - a.x, b.yHead - a.yHead) > min));

  async function prepareOverview() {
    const panelOpen = await page.evaluate((k) => window[k].state().panelOpen, key);
    if (!panelOpen) {
      await page.click('#reopen');
      await wait(page, (k) => window[k].state().panelOpen === true, key, 15000);
    }
    await page.click('#btn-reset');
    await wait(page, (k) => window[k].state().settled === true, key, 30000).catch(() => {});
    await pause(700);
  }

  async function tryPinPick(cand) {
    const beforeState = await page.evaluate((k) => window[k].state(), key);
    const beforeActive = beforeState.activeId;
    const point = { x: cand.x, y: cand.yHead };
    let hoverId = null, pointing = false, activeBeforeClick = beforeActive, activeAfterClick = beforeActive, attempts = 0, hit = false;
    for (let attempt = 1; attempt <= 4 && !hit; attempt++) {
      attempts = attempt;
      await page.mouse.move(cand.x - 3, cand.yHead - 2);
      await pause(110);
      await page.mouse.move(cand.x, cand.yHead);
      await pause(180);
      const hv = await page.evaluate((k) => ({ hoverId: window[k].state().hoverId, pointing: document.getElementById('gl').classList.contains('pointing'), activeId: window[k].state().activeId }), key);
      hoverId = hv.hoverId; pointing = hv.pointing; activeBeforeClick = hv.activeId;
      await page.mouse.click(cand.x, cand.yHead);
      await wait(page, ({ k, id }) => window[k].state().activeId === id, { k: key, id: cand.id }, 2500).then(() => true).catch(() => false);
      activeAfterClick = await page.evaluate((k) => window[k].state().activeId, key);
      if (activeAfterClick === cand.id) hit = true;
      else if (activeAfterClick !== activeBeforeClick) break;
      else await pause(150);
    }
    const rec = { id: cand.id, point, beforeActiveId: beforeActive, beforeClickActiveId: activeBeforeClick, hoverId, hoverPointing: pointing, activeAfterClick, attempts, hit };
    if (hit) {
      await wait(page, (k) => window[k].state().settled === true, key, 30000).catch(() => {});
      if (!report.screenshots['picked.png']) await shot(page, 'picked.png');
      rec.panelOpenAfterClick = await page.evaluate((k) => window[k].state().panelOpen, key);
      rec.closedByBtnClose = false;
      rec.resetSettled = false;
      if (rec.panelOpenAfterClick) {
        await page.click('#btn-close');
        await wait(page, (k) => window[k].state().panelOpen === false, key, 15000).catch(() => {});
        rec.closedByBtnClose = await page.evaluate((k) => window[k].state().panelOpen === false, key);
      }
      await page.click('#btn-reset');
      await wait(page, (k) => window[k].state().settled === true, key, 30000).catch(() => {});
      rec.resetSettled = await page.evaluate((k) => window[k].state().settled === true && window[k].state().panelOpen === false, key);
    }
    report.pinPicks.push(rec);
    return rec;
  }

  await prepareOverview();
  let cands = spacedCands(await grabCands());
  const activeScr0 = await activeScreen();
  report.checks.pinCandidates = { count: cands.length, ids: cands.map((c) => c.id), panelOpen: await page.evaluate((k) => window[k].state().panelOpen, key), activeScreen: activeScr0 };
  let pickA = null, pickB = null;
  for (const cand of cands) {
    const active0 = await page.evaluate((k) => window[k].state().activeId, key);
    if (active0 === cand.id) continue;
    if (activeScr0 && Math.hypot(cand.x - activeScr0.x, cand.yHead - activeScr0.y) < 32) continue;
    const rec = await tryPinPick(cand);
    if (rec.hit) { pickA = rec; break; }
  }
  let cands2 = [];
  if (pickA) {
    await prepareOverview();
    cands2 = spacedCands(await grabCands());
    const activeScr1 = await activeScreen();
    for (const cand of cands2) {
      if (cand.id === pickA.id) continue;
      if (Math.hypot(cand.x - pickA.point.x, cand.yHead - pickA.point.y) < 90) continue;
      const active0 = await page.evaluate((k) => window[k].state().activeId, key);
      if (active0 === cand.id) continue;
      if (activeScr1 && Math.hypot(cand.x - activeScr1.x, cand.yHead - activeScr1.y) < 32) continue;
      const rec = await tryPinPick(cand);
      if (rec.hit) { pickB = rec; break; }
    }
  }
  report.checks.pinHoverClick = {
    first: pickA, second: pickB,
    candidatesAfterRefocus: cands2.map((c) => c.id),
    activeBeforeIsOther: !!(pickA && pickB && pickA.beforeClickActiveId !== pickA.id && pickB.beforeClickActiveId !== pickB.id),
    panelSequence: !!(pickA && pickB && pickA.panelOpenAfterClick && pickA.closedByBtnClose && pickA.resetSettled && pickB.panelOpenAfterClick && pickB.closedByBtnClose && pickB.resetSettled),
  };
  if (!pickA || !pickB) fail('未能找到 2 个可真实悬停并点击命中的可见针柱（cands=' + cands.length + '，refocus=' + cands2.length + '）');
  else {
    if (pickA.hoverId !== pickA.id || !pickA.hoverPointing) fail('首站悬停未触发 hover/pointing（期望 ' + pickA.id + '，hoverId=' + pickA.hoverId + '，pointing=' + pickA.hoverPointing + '）');
    if (pickB.hoverId !== pickB.id || !pickB.hoverPointing) fail('次站悬停未触发 hover/pointing（期望 ' + pickB.id + '，hoverId=' + pickB.hoverId + '，pointing=' + pickB.hoverPointing + '）');
    if (pickA.beforeClickActiveId === pickA.id) fail('首站点击前 activeId 已等于目标站：' + pickA.id);
    if (pickB.beforeClickActiveId === pickB.id) fail('次站点击前 activeId 已等于目标站：' + pickB.id);
    if (pickA.activeAfterClick !== pickA.id) fail('首站真实鼠标点击未命中：' + pickA.id);
    if (pickB.activeAfterClick !== pickB.id) fail('次站真实鼠标点击未命中：' + pickB.id);
    if (!report.checks.pinHoverClick.panelSequence) fail('点击针柱后 #btn-close 关闭 / #btn-reset 复位并稳定的序列未全部通过');
  }
  await save();
  await page.close();

  // ---------- H. iframe 子框架真实交互 ----------
  console.log('H. iframe 嵌入与子框架真实交互');
  const embedPath = path.join(out, 'embed_test.html');
  await fs.writeFile(embedPath, '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>重庆 3D 旅行导览地图 iframe 嵌入测试</title><body style="margin:0;background:#0a1420"><iframe id="f" src="' + url + '" title="重庆 3D 旅行导览地图" style="border:0;width:100%;height:760px"></iframe></body></html>', 'utf8');
  const framePage = await browser.newPage();
  await framePage.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await setupPage(framePage, 'iframe');
  await framePage.goto(pathToFileURL(embedPath).href, { waitUntil: 'domcontentloaded', timeout: 120000 });
  let child = null;
  for (let t = 0; t < 80 && !child; t++) { child = framePage.frames().find((f) => f.url() === url); if (!child) await pause(500); }
  if (!child) fail('iframe 子框架不存在或未加载成品');
  else {
    await wait(child, (k) => window[k] && window[k].ready === true, key, 120000);
    const idF = report.ids[3];
    await child.click('#panel [data-tab="list"]');
    await child.click('#view-list .item[data-id="' + idF + '"]');
    await wait(child, ({ k, id }) => window[k].state().activeId === id, { k: key, id: idF }, 30000);
    await wait(child, () => { const i = document.querySelector('#ph-img'); return !!i && i.complete && i.naturalWidth >= 400; }, null, 30000);
    await wait(child, (k) => window[k].state().settled === true, key, 30000).catch(() => {});
    await pause(400);
    const camBefore = await child.evaluate((k) => window[k].state().cam, key);
    const pt = await child.evaluate(() => {
      const c = document.getElementById('gl');
      for (const p of [[240, 360], [300, 400], [200, 420], [320, 340], [180, 300]]) if (document.elementFromPoint(p[0], p[1]) === c) return { x: p[0], y: p[1] };
      for (let y = 140; y < innerHeight - 120; y += 20) for (let x = 30; x < 560; x += 20) if (document.elementFromPoint(x, y) === c) return { x, y };
      return null;
    });
    let panDist = 0, panOk = false, camAfter = camBefore;
    if (pt) {
      await framePage.mouse.move(pt.x, pt.y);
      await framePage.mouse.down();
      await framePage.mouse.move(pt.x + 150, pt.y + 55, { steps: 10 });
      await framePage.mouse.up();
      await wait(child, ({ k, x, z }) => { const c = window[k].state().cam; return Math.hypot(c.target[0] - x, c.target[2] - z) > 0.5; }, { k: key, x: camBefore.target[0], z: camBefore.target[2] }, 15000).catch(() => {});
      await wait(child, (k) => window[k].state().settled === true, key, 20000).catch(() => {});
      await pause(300);
      camAfter = await child.evaluate((k) => window[k].state().cam, key);
      panDist = Math.hypot(camAfter.target[0] - camBefore.target[0], camAfter.target[2] - camBefore.target[2]);
      panOk = panDist >= 1;
    }
    const info = await child.evaluate((k) => ({
      ready: window[k].ready, station: window[k].state().activeId,
      canvasWidth: document.getElementById('gl').clientWidth, canvasHeight: document.getElementById('gl').clientHeight,
      photo: document.querySelector('#ph-img') ? document.querySelector('#ph-img').naturalWidth : 0,
      listCount: document.querySelectorAll('#view-list .item').length,
      panelOpen: window[k].state().panelOpen,
    }), key);
    report.iframe = { expected: idF, ...info, drag: { point: pt, camBefore, camAfter, panDist: +panDist.toFixed(4), panOk } };
    report.checks.iframe = report.iframe;
    if (info.station !== idF) fail('iframe 内真实列表点击未选中目标站 ' + idF);
    if (!(info.canvasWidth >= 800 && info.canvasHeight >= 600)) fail('iframe 内画布尺寸不足：' + info.canvasWidth + 'x' + info.canvasHeight);
    if (!(info.photo >= 400)) fail('iframe 内照片未解码到 naturalWidth>=400');
    if (info.listCount !== 20) fail('iframe 内列表站点数不是 20');
    if (!panOk) fail('iframe 内真实拖动未改变相机（pan=' + panDist.toFixed(3) + '）');
    await child.evaluate((k) => window[k].setAnim(false), key);
  }
  await shot(framePage, 'iframe.png');
  await framePage.close();

  // ---------- I. 390px 移动端真实触控 ----------
  console.log('I. 390px 移动端真实触控选站与无横向溢出');
  const mobile = await browser.newPage();
  await mobile.setViewport({ width: 390, height: 844, deviceScaleFactor: 1, isMobile: true, hasTouch: true });
  await setupPage(mobile, 'mobile');
  await mobile.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await wait(mobile, (k) => window[k] && window[k].ready === true, key, 120000);
  await wait(mobile, () => { const i = document.querySelector('#ph-img'); return !!i && i.complete && i.naturalWidth >= 400; }, null, 30000);
  const idM = report.ids[1];
  await mobile.tap('#panel [data-tab="list"]');
  await pause(350);
  await mobile.tap('#view-list .item[data-id="' + idM + '"]');
  await wait(mobile, ({ k, id }) => window[k].state().activeId === id, { k: key, id: idM }, 30000);
  await wait(mobile, () => { const i = document.querySelector('#ph-img'); return !!i && i.complete && i.naturalWidth >= 400; }, null, 30000);
  const m = await mobile.evaluate((k) => {
    const img = document.querySelector('#ph-img');
    return {
      innerWidth: window.innerWidth, innerHeight: window.innerHeight,
      docScrollWidth: document.documentElement.scrollWidth, bodyScrollWidth: document.body.scrollWidth,
      docClientWidth: document.documentElement.clientWidth,
      canvasWidth: document.getElementById('gl').clientWidth, canvasHeight: document.getElementById('gl').clientHeight,
      photo: img ? img.naturalWidth : 0, photoInlineJpeg: !!img && String(img.src || '').startsWith('data:image/jpeg;base64,'),
      active: window[k].state().activeId, expected: window[k].stops[1].id,
      touchPoints: navigator.maxTouchPoints, listCount: document.querySelectorAll('#view-list .item').length,
      panelOpen: window[k].state().panelOpen,
      title: document.querySelector('#view-detail h2') ? document.querySelector('#view-detail h2').textContent : '',
    };
  }, key);
  m.expectedName = await mobile.evaluate(({ k, id }) => window[k].stops.find((s) => s.id === id).name, { k: key, id: idM });
  m.titleMatches = m.title === m.expectedName;
  m.noHorizontalOverflow = m.docScrollWidth <= 390 && m.bodyScrollWidth <= 390;
  report.mobile = m;
  report.checks.mobile = m;
  if (!m.noHorizontalOverflow) fail('390px 视口出现横向溢出：doc=' + m.docScrollWidth + ' body=' + m.bodyScrollWidth);
  if (m.active !== idM) fail('390px 触控选站失败（期望 ' + idM + '，实际 ' + m.active + '）');
  if (!(m.photo >= 400)) fail('390px 视口照片未解码到 naturalWidth>=400');
  if (m.canvasWidth !== 390) fail('390px 视口 canvas 宽度不是 390：' + m.canvasWidth);
  if (m.listCount !== 20) fail('390px 视口列表站点数不是 20：' + m.listCount);
  if (!(m.touchPoints >= 1)) fail('移动端未启用触控环境');
  if (!m.titleMatches) fail('390px 视口详情标题与目标站不一致');
  await shot(mobile, 'mobile.png');
  await mobile.close();

  // ---------- J. 运行时、网络与 SHA 绑定 ----------
  console.log('J. 运行时 / 外部请求 / SHA 复核');
  report.checks.runtime = {
    jsErrors: report.errors.length, externalHttpRequests: report.externalRequests.length,
    denied: report.denied.length, failedLocalRequests: report.failedRequests.length,
    noJsErrors: report.errors.length === 0, noExternalRequests: report.externalRequests.length === 0, noFailedLocalRequests: report.failedRequests.length === 0,
  };
  report.checks.jsErrors = report.errors.length === 0;
  report.checks.noNetworkRequests = report.externalRequests.length === 0;
  report.checks.noDeniedRequests = report.denied.length === 0;
  report.checks.licensePolicy = {
    unconfirmed: report.unconfirmedLicenses,
    allCheckedScopeShown: report.stations.every((s) => s.checks.licenseNote && s.checks.coordNotesShown),
    allWarnStateConsistent: report.stations.every((s) => s.checks.licenseWarn),
  };
  if (report.errors.length) fail('浏览器捕获脚本或控制台错误：' + report.errors.join(' | '));
  if (report.externalRequests.length) fail('运行时存在外部 HTTP/HTTPS 请求：' + report.externalRequests.join(' | '));
  if (report.denied.length) fail('存在被拒绝的请求：' + report.denied.join(' | '));
  if (report.failedRequests.length) fail('存在 denied/加载失败的本地资源请求：' + report.failedRequests.join(' | '));

  try { st = await fs.stat(target); report.endBytes = st.size; } catch (_) { report.endBytes = 0; }
  report.sha256End = await sha256(target);
  report.sha256Match = report.sha256Start === report.sha256End;
  report.checks.finalFile = { sha256Start: report.sha256Start, sha256End: report.sha256End, bytes: report.bytes, endBytes: report.endBytes, sameSize: report.bytes === report.endBytes, shaMatch: report.sha256Match };
  if (!report.sha256Match) fail('验收开始与结束的成品 SHA-256 不一致');
  if (report.bytes !== report.endBytes) fail('验收前后成品字节数不一致');

  const stationPassed = report.stations.filter((s) => Object.values(s.checks).every(Boolean)).length;
  report.stationSummary = { total: report.stations.length, passed: stationPassed };
  report.pinPickSummary = { tested: report.pinPicks.length, hit: report.pinPicks.filter((p) => p.hit).length };
  report.checks.stationList = { total: 20, passed: stationPassed, allPassed: stationPassed === 20 && report.stations.length === 20 };
  const phc = report.checks.pinHoverClick || {};
  const pinOk = !!(phc.first && phc.second && phc.panelSequence && phc.activeBeforeIsOther);
  report.pass = report.issues.length === 0 && stationPassed === 20 && report.stations.length === 20 && pinOk && report.sha256Match && report.bytes === report.endBytes
    && report.errors.length === 0 && report.externalRequests.length === 0 && report.denied.length === 0 && report.failedRequests.length === 0
    && !!diff && diff.changed === 0;
  report.finishedAt = new Date().toISOString();
  console.log('验收结果：', JSON.stringify({
    pass: report.pass, sha256: report.sha256End, bytes: report.endBytes, stationsPassed: stationPassed,
    pinPicks: report.pinPickSummary, frozenPixels: { changed: diff.changed, totalPixels: diff.totalPixels, maxChannelDelta: diff.maxChannelDelta },
    controls: { pan: report.controls.panDist, zoom: [report.controls.zoomBefore, report.controls.zoomAfter], rotate: [report.controls.rotationBefore, report.controls.rotationAfter] },
    tourDone: report.tour.complete && report.tour.complete.noWrap,
    iframePan: report.iframe.drag ? report.iframe.drag.panDist : null, mobileOverflow: m.noHorizontalOverflow,
    jsErrors: report.errors.length, externalRequests: report.externalRequests.length, denied: report.denied.length, issues: report.issues,
  }, null, 2));
  report.phase = 'J-final';
  await save();
  if (!report.pass) await archiveFailure();
} catch (error) {
  report.errors.push(error.stack || error.message || String(error));
  fail('验收中止：' + (error.message || String(error)));
  report.pass = false;
  report.finishedAt = new Date().toISOString();
  try { st = await fs.stat(target); report.endBytes = st.size; report.sha256End = await sha256(target); report.sha256Match = report.sha256Start === report.sha256End; } catch (_) {}
  await save().catch(() => {});
  await archiveFailure().catch(() => {});
  if (browser) await browser.close().catch(() => {});
  console.log(JSON.stringify({ pass: false, issues: report.issues, errors: report.errors }, null, 2));
  process.exit(1);
}
if (browser) await browser.close().catch(() => {});
process.exitCode = report.pass ? 0 : 1;
