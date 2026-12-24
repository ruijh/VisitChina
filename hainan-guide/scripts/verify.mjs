// 海南 20 站单文件 3D 地图 —— 全量真实验收（真实 Chrome + Puppeteer）
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { execFileSync } from 'node:child_process';
import { runDesktopFlows } from './verify_flows.mjs';
import { runEmbedAndMobile } from './verify_embed_mobile.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const VERIFY = path.join(ROOT, 'verify');
const HIST = path.join(VERIFY, 'failed-history');
const HTML = path.join(ROOT, 'dist', 'hainan-3d-travel-map.html');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const URL_MAIN = pathToFileURL(HTML).href;
const WARN = '未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）';
fs.mkdirSync(HIST, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const sha256 = (b) => crypto.createHash('sha256').update(b).digest('hex');
const startedAt = new Date().toISOString();
const stamp = startedAt.replace(/[:.]/g, '-');
for (const fn of ['report.json', 'verification-summary.json']) {
  const fp = path.join(VERIFY, fn);
  if (fs.existsSync(fp)) fs.copyFileSync(fp, path.join(HIST, stamp + '_' + fn));
}
const report = { province: 'hainan', phase: 'J-final', target: HTML, startedAt, finishedAt: null, sha256: null, sha256End: null, shaMatch: false, bytes: 0, endBytes: 0, buildInfoMatch: false, checks: {}, data: {}, main: {}, stations: [], stationsPassed: 0, pinPicksTested: 0, pinPicksHit: 0, pinHoverClick: [], tour: {}, collapsed: {}, iframe: {}, mobile: {}, screenshots: [], unconfirmedLicenses: [], issues: [], errors: [], denied: [], externalRequests: [], failedRequests: [] };
const issues = report.issues;
function check(name, cond, detail) { report.checks[name] = cond ? true : (detail === undefined ? false : { ok: false, detail }); if (!cond) issues.push(name + (detail !== undefined ? ': ' + JSON.stringify(detail).slice(0, 400) : '')); return !!cond; }

// ============ A. 单文件 HTML 数据核查（Node 侧）
const htmlBuf0 = fs.readFileSync(HTML);
report.sha256 = sha256(htmlBuf0); report.bytes = htmlBuf0.length;
const htmlStr = htmlBuf0.toString('utf8');
const bi = JSON.parse(fs.readFileSync(path.join(ROOT, 'dist', 'build-info.json'), 'utf8'));
report.buildInfoMatch = bi.htmlSha256 === report.sha256 && bi.bytes === report.bytes;
check('data.buildInfoMatchesHtml', report.buildInfoMatch, { info: bi.htmlSha256, actual: report.sha256, b1: bi.bytes, b2: report.bytes });
const dm = htmlStr.match(/window\.__HAINAN_DATA__ = (\{[\s\S]*?\});\s*<\/script>/);
report.data.parsed = false;
let D = null;
try { D = JSON.parse(dm[1]); report.data.parsed = true; } catch (e) { issues.push('DATA parse failed: ' + e.message); }
const PRAC = ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'];
const dc = { ids: [], names: [], uniqueIds: false, uniqueNames: false, orderMatches: false, allChecked: false, photoMetaComplete: false, embeddedShaOk: false, finalShaOk: false, dimsOk: false, highlightsOk: false, tipsOk: false, practicalOk: false, dynamicOfficialOk: false, sourcesOk: false, objectKindOk: false, licenseWarnOk: false, unconfirmedConsistent: false, inlineOnly: false, noExternalTags: false, externalSrc: [], photos: [], sizes: [] };
if (D) {
  const A = D.attractions || [];
  dc.ids = A.map((a) => a.id); dc.names = A.map((a) => a.name);
  dc.uniqueIds = A.length === 20 && new Set(dc.ids).size === 20;
  dc.uniqueNames = new Set(dc.names).size === 20;
  dc.orderMatches = Array.isArray(D.order) && D.order.length === 20 && D.order.join(',') === dc.ids.join(',') && bi.stops.map((s) => s.id).join(',') === D.order.join(',') && bi.stationCount === 20 && bi.photoCount === 20;
  dc.allChecked = A.every((a) => a.photo && a.photo.checked === true && !!a.photo.checkedAt && /核验/.test(a.photo.checkedScope || '') && (a.photo.visualEvidence || '').length >= 8);
  dc.highlightsOk = A.every((a) => Array.isArray(a.highlights) && a.highlights.length >= 5);
  dc.tipsOk = A.every((a) => Array.isArray(a.tips) && a.tips.length >= 3);
  dc.practicalOk = A.every((a) => a.practical && PRAC.every((k) => String(a.practical[k] || '').trim().length > 0));
  dc.dynamicOfficialOk = A.every((a) => ['ticket', 'booking', 'hours', 'bestSeason'].every((k) => /官方/.test(a.practical[k] || '') && /公告/.test(a.practical[k] || '')) && a.booking === a.practical.booking && /官方/.test(a.booking || '') && /公告/.test(a.booking || ''));
  dc.sourcesOk = A.every((a) => Array.isArray(a.sources) && a.sources.some((u) => /^https?:\/\//.test(u)));
  dc.objectKindOk = A.every((a) => !!a.objectKind && (a.coordNotes || '').length >= 10 && /代表点|不代表|精度|非精确|非固定|米级|指引|公告为准/.test(a.coordNotes || ''));
  dc.photoMetaComplete = A.every((a) => { const p = a.photo || {}; const luOk = p.licenseUrl ? /^https?:\/\//.test(p.licenseUrl) : /Public domain|CC0/i.test(p.license || ''); return typeof p.author === 'string' && p.author.trim().length > 1 && typeof p.license === 'string' && p.license.trim().length > 1 && luOk && /^https?:\/\//.test(p.sourcePage || '') && p.sourcePage.indexOf('commons.wikimedia.org') > 0 && typeof p.usageConfirmed === 'boolean' && typeof p.sha256 === 'string' && /^[0-9a-f]{64}$/.test(p.sha256) && typeof p.embeddedSha256 === 'string' && /^[0-9a-f]{64}$/.test(p.embeddedSha256); });
  for (const a of A) {
    const p = a.photo || {};
    const srcM = /^data:image\/jpeg;base64,(.+)$/.exec(p.src || '');
    let embSha = '', embBytes = 0;
    if (srcM) { const buf = Buffer.from(srcM[1], 'base64'); embSha = sha256(buf); embBytes = buf.length; }
    const finalFp = path.join(ROOT, 'photos', 'final', a.id + '.jpg');
    const finSha = fs.existsSync(finalFp) ? sha256(fs.readFileSync(finalFp)) : '';
    const buildFp = path.join(ROOT, 'build', 'photos', a.id + '.jpg');
    const buildSha = fs.existsSync(buildFp) ? sha256(fs.readFileSync(buildFp)) : '';
    const infoPhoto = (bi.photos || []).find((x) => x.id === a.id) || {};
    dc.photos.push({ id: a.id, file: p.file, title: p.title, author: p.author, license: p.license, licenseUrl: p.licenseUrl, sourcePage: p.sourcePage, usageConfirmed: p.usageConfirmed, checked: p.checked, checkedScope: p.checkedScope, checkedAt: p.checkedAt, visualEvidence: p.visualEvidence, licenseWarning: p.licenseWarning, sha256: p.sha256, embeddedSha256: p.embeddedSha256, embeddedMatches: embSha === p.embeddedSha256 && embSha === buildSha && infoPhoto.embeddedSha256 === p.embeddedSha256, finalMatches: finSha === p.sha256 && infoPhoto.sha256 === p.sha256, embeddedBytes: embBytes, w: p.w, h: p.h, origW: p.origW, origH: p.origH });
    dc.sizes.push({ id: a.id, w: p.w, h: p.h, origW: p.origW, origH: p.origH });
  }
  dc.embeddedShaOk = dc.photos.length === 20 && dc.photos.every((x) => x.embeddedMatches);
  dc.finalShaOk = dc.photos.length === 20 && dc.photos.every((x) => x.finalMatches);
  dc.dimsOk = dc.photos.length === 20 && dc.photos.every((x) => x.w >= 400 && x.h >= 400 && x.origW >= 400 && x.origH >= 400);
  dc.licenseWarnOk = A.every((a) => { const p = a.photo || {}; return p.usageConfirmed === true ? p.licenseWarning === '' : (String(p.licenseWarning).indexOf('未确认开放许可') >= 0 && p.licenseWarning === WARN); });
  dc.unconfirmedConsistent = Array.isArray(D.unconfirmedLicenses) && D.unconfirmedLicenses.slice().sort().join(',') === A.filter((a) => a.photo && !a.photo.usageConfirmed).map((a) => a.id).sort().join(',') && String(D.licenseWarning || '').indexOf('未确认开放许可') >= 0 && Array.isArray(bi.unconfirmedLicenses) && bi.unconfirmedLicenses.slice().sort().join(',') === D.unconfirmedLicenses.slice().sort().join(',');
  dc.inlineOnly = A.length === 20 && A.every((a) => /^data:image\/jpeg;base64,/.test(a.photo.src || '')) && ['terrain', 'normal', 'mask'].every((k) => /^data:image\/(jpeg|png);base64,/.test((D.assets || {})[k] || ''));
  dc.noExternalTags = (htmlStr.match(/<script[^>]+src=/gi) || []).length === 0 && (htmlStr.match(/<link[^>]+href=/gi) || []).length === 0 && (htmlStr.match(/@import\s+url/gi) || []).length === 0;
  dc.externalSrc = [...htmlStr.matchAll(/(?:src|href)="(https?:\/\/[^"]+)"/g)].map((m) => m[1]);
}
report.data = { ...report.data, ...dc, photos: dc.photos };
report.unconfirmedLicenses = D ? (D.unconfirmedLicenses || []) : [];
report.checks.data = true;
check('data.20UniqueIdsAndNames', dc.uniqueIds && dc.uniqueNames, { ids: dc.ids.length });
check('data.orderMatchesBuildInfo', dc.orderMatches);
check('data.checkedTrueAndVisualEvidence', dc.allChecked && dc.photoMetaComplete, { allChecked: dc.allChecked, meta: dc.photoMetaComplete });
check('data.embeddedJpegShaAndFinalSha', dc.embeddedShaOk && dc.finalShaOk, { emb: dc.embeddedShaOk, fin: dc.finalShaOk });
check('data.dims>=400', dc.dimsOk);
check('data.highlights>=5', dc.highlightsOk);
check('data.tips>=3', dc.tipsOk);
check('data.sixPracticalFields', dc.practicalOk);
check('data.dynamicOfficialWording', dc.dynamicOfficialOk);
check('data.sourcesHttp', dc.sourcesOk);
check('data.objectKindNonPrecise', dc.objectKindOk);
check('data.licenseWarningAndUnconfirmedList', dc.licenseWarnOk && dc.unconfirmedConsistent);
check('data.inlineAssetsPhotosOnly', dc.inlineOnly && dc.noExternalTags, { inline: dc.inlineOnly, tags: dc.noExternalTags });
const ctx = { report, check, sleep, ROOT, VERIFY, HTML, URL_MAIN, CHROME, attach, issues, ids: dc.ids.length === 20 ? dc.ids : [], unconfirmed: report.unconfirmedLicenses, path, fs, puppeteer, pathToFileURL, execFileSync };
function attach(page) {
  page.on('pageerror', (e) => report.errors.push({ type: 'pageerror', msg: String(e).slice(0, 300) }));
  page.on('console', (m) => { const t = m.text(); if (m.type() === 'error') report.errors.push({ type: 'console', msg: t.slice(0, 300) }); if (/denied|refused to|permissions policy|not allowed/i.test(t)) report.denied.push({ type: m.type(), msg: t.slice(0, 300) }); });
  page.on('request', (r) => { const u = r.url(); if (!/^(file:|data:|blob:|about:)/i.test(u)) report.externalRequests.push(u.slice(0, 200)); });
  page.on('requestfailed', (r) => { const f = r.failure(); const err = f ? f.errorText : ''; const u = r.url(); if (!/^(data:|blob:)/i.test(u) && err.indexOf('ERR_ABORTED') < 0) report.failedRequests.push({ url: u.slice(0, 200), err: err }); });
}

// ============ B/C. 真实 Chrome 流程
let crash = null;
try {
  if (!D) throw new Error('DATA 无法解析，终止浏览器流程');
  await runDesktopFlows(ctx);
  await runEmbedAndMobile(ctx);
} catch (e) {
  crash = String(e && e.stack ? e.stack : e).slice(0, 600);
  issues.push('exception: ' + String(e && e.message ? e.message : e).slice(0, 300));
  report.exception = crash;
} finally {
  try { if (ctx.browser) await ctx.browser.close(); } catch (e) { /* 忽略 */ }
}

// ============ 通用收尾检查
report.noNetworkRequests = report.externalRequests.length === 0;
report.jsErrors = report.errors.length === 0;
report.noDenied = report.denied.length === 0;
report.noFailedRequests = report.failedRequests.length === 0;
const htmlBufEnd = fs.readFileSync(HTML);
report.sha256End = sha256(htmlBufEnd); report.endBytes = htmlBufEnd.length;
report.shaMatch = report.sha256End === report.sha256 && report.endBytes === report.bytes;
report.finalFile = { sha256Start: report.sha256, sha256End: report.sha256End, bytesStart: report.bytes, bytesEnd: report.endBytes, shaMatch: report.shaMatch, buildInfoSha: bi.htmlSha256, sameAsBuild: bi.htmlSha256 === report.sha256End };
check('runtime.noExternalRequests', report.noNetworkRequests, report.externalRequests.slice(0, 5));
check('runtime.jsErrorsZero', report.jsErrors, report.errors.slice(0, 5));
check('runtime.deniedZero', report.noDenied && report.noFailedRequests, { denied: report.denied.slice(0, 5), failed: report.failedRequests.slice(0, 5) });
check('finalFile.sha256StartEndMatchFinalHtml', report.shaMatch && bi.htmlSha256 === report.sha256End, report.finalFile);
report.finishedAt = new Date().toISOString();
const pass = Object.values(report.checks).every((v) => v === true) && issues.length === 0 && !crash;
report.pass = pass;
fs.writeFileSync(path.join(VERIFY, 'report.json'), JSON.stringify(report, null, 1), 'utf8');
const summary = { pass, province: 'hainan', phase: 'J-final', updatedAt: report.finishedAt, startedAt: report.startedAt, target: HTML, bytes: report.bytes, endBytes: report.endBytes, sha256: report.sha256, sha256Start: report.sha256, sha256End: report.sha256End, sha256Match: report.shaMatch, buildInfoSha256: bi.htmlSha256, stations: report.stations.length || (D ? D.attractions.length : 0), stationsPassed: report.stationsPassed || 0, pinPicksTested: report.pinPicksTested || 0, pinPicksHit: report.pinPicksHit || 0, checks: report.checks, issues: report.issues, errors: report.errors, denied: report.denied, externalRequests: report.externalRequests, failedRequests: report.failedRequests, unconfirmedLicenses: report.unconfirmedLicenses, licenseGlobalVisible: report.main && report.main.license ? report.main.license.globalVisible : null, photosChecked: D ? D.attractions.filter((a) => a.photo.checked === true).length : 0, mobile: report.mobile ? { innerWidth: report.mobile.layout0 && report.mobile.layout0.innerWidth, docScrollWidth: report.mobile.docScrollWidth, active: report.mobile.active, photoW: report.mobile.photoW } : null, report: 'verify/report.json', screenshots: report.screenshots };
fs.writeFileSync(path.join(VERIFY, 'verification-summary.json'), JSON.stringify(summary, null, 1), 'utf8');
if (!pass) fs.copyFileSync(path.join(VERIFY, 'report.json'), path.join(HIST, stamp + '_report_failed.json'));
console.log('PASS', pass, '| checks', Object.values(report.checks).filter((v) => v === true).length + '/' + Object.keys(report.checks).length, '| stations', report.stationsPassed, '| pins', report.pinPicksHit + '/' + report.pinPicksTested);
console.log('sha256', report.sha256, '=>', report.sha256End, 'match', report.shaMatch, '| bytes', report.bytes);
if (issues.length) console.log('ISSUES', issues.slice(0, 12));
if (report.errors.length) console.log('ERRORS', report.errors.slice(0, 5));
process.exit(pass ? 0 : 1);
