// 广东 3D 旅行地图真实 Chrome 全量验收：a) 20 站列表与内容 b) 可见针柱真实悬停+点击 c) 自动导览全流程
// d) 冻结两帧像素差异 e) 收起侧栏后的真实平移/缩放/旋转 f) iframe 子 frame 真实选站与翻页 g) 390px 触控选站与无横向溢出 h) 0 JS 错误 / 0 外部 HTTP
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const FILE = path.join(ROOT, 'dist/guangdong-3d-travel-map.html');
const OUT = path.join(ROOT, 'verify');
const SHOTS = path.join(OUT, 'shots');
const HIST = path.join(OUT, 'failed-history');
fs.mkdirSync(SHOTS, { recursive: true });
fs.mkdirSync(HIST, { recursive: true });

const shaOf = () => crypto.createHash('sha256').update(fs.readFileSync(FILE)).digest('hex');
const sha0 = shaOf();
const bytes0 = fs.statSync(FILE).size;
const EXE = process.env.BROWSER || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const PY = process.env.PYTHON || 'py';
const PY_ARGS = PY === 'py' ? ['-3'] : [];
const read = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
const manifest = read('build/build-manifest.json');
const stopsSrc = read('data/stations-source.json');
const metaRows = read('data/photos/final/metadata.json');
const metaById = new Map(metaRows.map((m) => [m.id, m]));

// 与 scripts/build-data.mjs 完全一致的作者归一化：strip HTML -> decode entities -> collapse whitespace -> 去 "User:" 前缀
const decodeEntities = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|[a-z][a-z0-9]+);/gi, (m, e) => {
  const k = e.toLowerCase();
  if (k[0] === '#') {
    const n = k[1] === 'x' ? parseInt(k.slice(2), 16) : parseInt(k.slice(1), 10);
    return Number.isFinite(n) ? String.fromCodePoint(n) : m;
  }
  return ({ amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' })[k] ?? m;
});
const plainText = (s) => decodeEntities(String(s ?? '').replace(/<[^>]*>/g, '')).replace(/\s+/g, ' ').trim();
const plainAuthor = (s) => plainText(s).replace(/^User:/i, '').trim();

const stops = stopsSrc.map((s) => {
  const m = metaById.get(s.id);
  if (!m) throw new Error('missing photo metadata for ' + s.id);
  return {
    ...s,
    photoMeta: {
      ...m,
      author: plainAuthor(m.artistDisplay || m.artist),
      licenseExpected: (m.licenseUrl || '').replace(/^http:/, 'https:'),
      unconfirmed: !!m.unconfirmedLicence || m.licenseConfirmedOpen === false,
    },
  };
});

const ARGS = process.argv.slice(2);
const RUN_ALL = ARGS.length === 0;
const WANT = (name) => RUN_ALL || ARGS.includes(name);

const report = {
  schemaVersion: 2,
  when: new Date().toISOString(),
  project: 'guangdong-guide',
  html: { path: 'dist/guangdong-3d-travel-map.html', bytes: bytes0, sha256: sha0 },
  manifest: { path: 'build/build-manifest.json', sha256: manifest.sha256, bytes: manifest.bytes, builtAt: manifest.builtAt },
  browser: {
    executable: EXE,
    engine: 'real Chrome (headless) driven by playwright-core; WebGL via ANGLE SwiftShader',
    input: 'real Playwright mouse move/down/up/wheel/right-button, CDP Input.dispatchTouchEvent, real DOM button/list clicks; station selection for checks never uses internal goto/select; tour driven by real #btn-play clicks',
  },
  mode: RUN_ALL ? 'all' : ARGS.join('+'),
  pass: false,
  status: 'incomplete',
  checks: [], stationChecks: [], pinChecks: [], errors: [], externalHttp: [], dataUrlFailures: [],
};
let mode = 'init';
const check = (id, passed, evidence) => {
  report.checks.push({ id, passed: Boolean(passed), mode, evidence });
  console.log((passed ? 'PASS ' : 'FAIL ') + '[' + mode + '] ' + id + ' ' + JSON.stringify(evidence).slice(0, 460));
};
const modeErrors = () => report.errors.filter((e) => e.mode === mode);
const modeHttp = () => report.externalHttp.filter((e) => e.mode === mode);
const closeMode = () => {
  check('zero-js-errors', modeErrors().length === 0, modeErrors());
  check('zero-external-http', modeHttp().length === 0, modeHttp());
};

const browser = await chromium.launch({
  executablePath: EXE,
  headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'],
});

function observe(p) {
  p.on('pageerror', (e) => report.errors.push({ mode, type: 'pageerror', text: e.message }));
  p.on('console', (m) => { if (m.type() === 'error') report.errors.push({ mode, type: 'console-error', text: m.text() }); });
  p.on('request', (r) => { if (/^https?:\/\//i.test(r.url())) report.externalHttp.push({ mode, url: r.url(), type: r.resourceType() }); });
  p.on('requestfailed', (r) => {
    const u = r.url();
    const err = r.failure() ? r.failure().errorText : '';
    if (/^data:/i.test(u)) report.dataUrlFailures.push({ mode, url: u.slice(0, 80), error: err });
    else report.errors.push({ mode, type: 'requestfailed', text: u + ' ' + err });
  });
}

async function open(query = '', options = {}) {
  const context = await browser.newContext({
    viewport: options.viewport || { width: 1440, height: 900 },
    deviceScaleFactor: 1,
    hasTouch: !!options.touch,
    isMobile: !!options.touch,
  });
  const page = await context.newPage();
  observe(page);
  await page.goto(pathToFileURL(FILE).href + query, { timeout: 120000 });
  await page.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 120000 });
  await page.waitForTimeout(600);
  return { context, page };
}
async function waitFrames(page, n = 12) {
  await page.evaluate((n) => new Promise((res) => { let i = 0; function go() { if (++i >= n) res(); else requestAnimationFrame(go); } requestAnimationFrame(go); }), n);
}
async function waitSettled(page, extra = 4) {
  await page.waitForFunction(() => !window.__guide.camera().animating, null, { timeout: 90000, polling: 100 });
  await waitFrames(page, extra);
  await page.waitForTimeout(150);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function snap(page) {
  return await page.evaluate(() => {
    const g = window.__guide;
    const s = g.state();
    const c = g.camera();
    const d = document.querySelector('#tab-detail .detail');
    const dn = d ? d.querySelector('.d-name') : null;
    const detailName = dn ? Array.prototype.filter.call(dn.childNodes, (n) => n.nodeType === 3).map((n) => n.textContent).join('').trim() : null;
    const toast = document.getElementById('toast');
    return {
      index: s.index, playing: s.playing, phase: s.phase, progress: Math.round(s.progress * 1000) / 1000,
      frames: s.frames, avgDt: Math.round(s.avgDt * 1000) / 1000, activeId: s.activeId, sidebarOpen: s.sidebarOpen, tab: s.tab,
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

async function inputSelected(page) {
  return await page.evaluate(() => {
    const d = document.querySelector('#tab-detail .detail');
    const txt = (el) => (el ? el.textContent : null);
    const img = d ? d.querySelector('.d-photo img') : null;
    const dn = d ? d.querySelector('.d-name') : null;
    const name = dn ? Array.prototype.filter.call(dn.childNodes, (n) => n.nodeType === 3).map((n) => n.textContent).join('').trim() : null;
    const lic = d ? d.querySelector('.photo-license') : null;
    const licA = d ? d.querySelector('.photo-license-link') : null;
    const licT = d ? d.querySelector('.photo-license-text') : null;
    const warn = d ? d.querySelector('#licence-warning') : null;
    const where = d ? d.querySelector('.d-where') : null;
    const credit = d ? d.querySelector('.photo-credit') : null;
    const srcA = d ? d.querySelector('.photo-source') : null;
    return {
      id: d ? d.dataset.id : null, name,
      tagline: txt(d ? d.querySelector('.d-tag') : null),
      summary: txt(d ? d.querySelector('.d-summary') : null),
      objectKind: d ? d.dataset.objectKind : null,
      photo: {
        present: !!img, complete: !!(img && img.complete),
        naturalWidth: img ? img.naturalWidth : 0, naturalHeight: img ? img.naturalHeight : 0,
        srcPrefix: img ? img.src.slice(0, 23) : null, alt: img ? img.alt : null,
      },
      title: txt(d ? d.querySelector('.photo-title') : null),
      author: txt(d ? d.querySelector('.photo-author') : null),
      licenseText: txt(lic),
      licenseHref: licA ? licA.getAttribute('href') : null,
      licensePlain: licT ? licT.textContent : null,
      sourceHref: srcA ? srcA.getAttribute('href') : null,
      creditId: credit ? credit.dataset.photoId : null,
      licenseConfirmed: credit ? credit.dataset.licenseConfirmed : null,
      capTag: txt(d ? d.querySelector('.cap-tag') : null),
      caption: txt(d ? d.querySelector('.cap-text') : null),
      warningVisible: !!(warn && warn.getBoundingClientRect().height > 0), warningText: txt(warn),
      highlights: d ? [...d.querySelectorAll('.hl li')].map((li) => li.textContent) : [],
      tips: d ? [...d.querySelectorAll('.tips li')].map((li) => li.textContent) : [],
      fields: d ? [...d.querySelectorAll('.fact')].map((f) => ({ key: f.dataset.field, label: txt(f.querySelector('b')), value: txt(f.querySelector('span')), text: f.textContent })) : [],
      factNote: txt(d ? d.querySelector('.fact-note') : null),
      whereKind: where ? where.dataset.objectKind : null,
      whereCoord: txt(where ? where.querySelector('.where-coord') : null),
      whereNotes: where ? [...where.querySelectorAll('.where-note')].map((n) => n.textContent) : [],
      sourceLinks: d ? [...d.querySelectorAll('.src-line a')].map((a) => a.getAttribute('href')) : [],
    };
  });
}

const FIELD_LABELS = { bestSeason: '最佳季节', duration: '建议时长', hours: '开放时间', ticket: '票价（动态）', booking: '预约须知', transport: '交通' };
const camDelta = (a, b) => Math.max.apply(null, ['tx', 'ty', 'tz', 'theta', 'phi', 'dist'].map((k) => Math.abs(a[k] - b[k])));

try {
  // ------------------------------------------------------------------ a) 20 站列表逐站真实点击 + 内容/照片/作者/来源/许可/看点/贴士/六项字段
  if (WANT('static')) {
    mode = 'static';
    const { context, page } = await open('?q=low');
    const pageNotice = await page.evaluate(() => {
      const n = document.getElementById('page-notice');
      if (!n) return null;
      const r = n.getBoundingClientRect();
      return { text: n.textContent, visible: r.width > 0 && r.height > 0, height: Math.round(r.height), width: Math.round(r.width), pointerEvents: getComputedStyle(n).pointerEvents };
    });
    const introText = await page.evaluate(() => { const d = document.querySelector('#tab-detail .detail'); return d ? d.textContent : ''; });
    const noticeOk = !!(pageNotice && pageNotice.visible && pageNotice.pointerEvents === 'none'
      && pageNotice.text.includes('授权未确认') && pageNotice.text.includes('公开再利用前须先获得权利人许可')
      && pageNotice.text.includes('以官方公告为准') && pageNotice.text.includes('非米级导航'));
    const introOk = introText.includes('照片许可警示') && introText.includes('授权未确认') && introText.includes('动态信息') && introText.includes('以官方公告为准');
    check('page-licence-and-dynamic-disclaimers', noticeOk && introOk, { pageNotice, introChecks: { hasLicenceWarning: introText.includes('照片许可警示'), hasUnconfirmed: introText.includes('授权未确认'), hasDynamic: introText.includes('动态信息') } });

    const listMeta = await page.evaluate(() => ({
      count: document.querySelectorAll('.item').length,
      ids: [...document.querySelectorAll('.item')].map((el) => el.dataset.id),
      names: [...document.querySelectorAll('.item .it-main b')].map((el) => el.textContent),
      no: [...document.querySelectorAll('.item .it-no')].map((el) => el.textContent),
      thumbs: [...document.querySelectorAll('.item img.it-thumb')].map((im) => ({ src: im.src.slice(0, 23), hasThumb: !!im })),
    }));
    await page.click('[data-tab="list"]');
    const expectedIds = stops.map((s) => s.id);
    // 列表按等级（S/A/B）分组展示是有意设计：按 id 集合与逐项名称核对，不要求 DOM 顺序等于数据顺序
    const nameById = new Map(listMeta.ids.map((id, i) => [id, listMeta.names[i]]));
    const listOrderOk = listMeta.ids.length === 20 && new Set(listMeta.ids).size === 20 && expectedIds.every((id) => nameById.get(id) === stops.find((s) => s.id === id).name);
    check('list-20-items-match-stations', listMeta.count === 20 && listOrderOk && listMeta.thumbs.length === 20 && listMeta.thumbs.every((t) => t.src === 'data:image/jpeg;base64,'), { count: listMeta.count, ids: listMeta.ids, names: listMeta.names, no: listMeta.no, thumbs: listMeta.thumbs.slice(0, 2) });

    for (let i = 0; i < stops.length; i++) {
      const s = stops[i];
      const m = s.photoMeta;
      const unconfirmed = m.unconfirmed;
      const expectedAuthor = '摄影作者：' + m.author;
      await page.click('[data-tab="list"]');
      const item = page.locator('.item').filter({ hasText: s.name });
      const cnt = await item.count();
      const itemId = cnt ? await item.first().getAttribute('data-id') : null;
      await item.first().scrollIntoViewIfNeeded();
      let thumbOk = false;
      try {
        await page.waitForFunction((id) => { const im = document.querySelector('.item[data-id="' + id + '"] img.it-thumb'); return !!(im && im.complete && im.naturalWidth > 0); }, s.id, { timeout: 8000 });
        thumbOk = true;
      } catch (_) { thumbOk = false; }
      const itemInfo = await page.evaluate((id) => {
        const el = document.querySelector('.item[data-id="' + id + '"]');
        if (!el) return null;
        const im = el.querySelector('img.it-thumb');
        return {
          name: el.querySelector('.it-main b') ? el.querySelector('.it-main b').textContent : null,
          city: el.querySelector('.it-main em') ? el.querySelector('.it-main em').textContent : null,
          tag: el.querySelector('.it-tag') ? el.querySelector('.it-tag').textContent : null,
          no: el.querySelector('.it-no') ? el.querySelector('.it-no').textContent : null,
          thumbLoaded: !!(im && im.complete && im.naturalWidth > 0 && im.naturalHeight > 0),
          thumbSrc: im ? im.src.slice(0, 23) : null,
        };
      }, s.id);
      await item.first().click({ noWaitAfter: true, timeout: 60000 });
      await page.waitForFunction((id) => { const d = document.querySelector('#tab-detail .detail'); const im = d && d.querySelector('.d-photo img'); return !!(d && d.dataset.id === id && im && im.complete && im.naturalWidth > 0); }, s.id, { timeout: 15000 });
      await waitFrames(page, 2);
      const got = await inputSelected(page);
      const fieldChecks = {};
      for (const k of Object.keys(FIELD_LABELS)) {
        const f = got.fields.find((x) => x.key === k);
        const expectedText = FIELD_LABELS[k] + String(s[k] ?? '');
        fieldChecks[k] = { expected: expectedText, actual: f ? f.text : null, ok: !!(f && f.text === expectedText && f.value === String(s[k] ?? '')) };
      }
      const notesAll = got.whereNotes.join(' ');
      const cond = {
        listItemClick: cnt === 1 && itemId === s.id && itemInfo && itemInfo.name === s.name,
        listThumbDecoded: !!(thumbOk && itemInfo && itemInfo.thumbLoaded && itemInfo.thumbSrc === 'data:image/jpeg;base64,'),
        id: got.id === s.id,
        name: got.name === s.name,
        tagline: got.tagline === s.tagline,
        summary: got.summary === s.summary,
        objectKind: got.objectKind === s.objectKind && got.whereKind === s.objectKind,
        photoDecoded: !!(got.photo.complete && got.photo.naturalWidth >= 400 && got.photo.naturalHeight >= 200 && got.photo.srcPrefix === 'data:image/jpeg;base64,' && got.photo.alt === s.name + ' 实拍照片' && got.photo.naturalWidth === m.decoded.width && got.photo.naturalHeight === m.decoded.height),
        title: got.title === m.title,
        author: got.author === expectedAuthor && !/[<>]/.test(String(got.author)) && !/&[a-z#0-9]+;/i.test(String(got.author)),
        source: got.sourceHref === m.pageUrl,
        licence: !!(got.licenseText && got.licenseText.includes(m.license) && (m.licenseExpected ? got.licenseHref === m.licenseExpected : (!got.licenseHref && got.licensePlain === m.license))),
        licenceConfirmedFlag: got.licenseConfirmed === (unconfirmed ? 'false' : 'true'),
        licenceWarning: !!(got.warningVisible && got.warningText && got.warningText.length > 10 && got.warningText.includes(unconfirmed ? '授权未确认：公开再利用前须先获得权利人许可' : m.licenceCaution)),
        unconfirmedCaption: unconfirmed ? ((got.capTag || '').includes('授权未确认') && (got.caption || '').includes('授权未确认：公开再利用前须先获得权利人许可')) : true,
        creditId: got.creditId === s.id,
        highlights: got.highlights.length >= 5 && JSON.stringify(got.highlights) === JSON.stringify(s.highlights),
        tips: got.tips.length >= 3 && JSON.stringify(got.tips) === JSON.stringify(s.tips),
        sixFields: Object.keys(FIELD_LABELS).every((k) => fieldChecks[k].ok),
        dynamicCaution: !!(got.factNote && got.factNote.includes('动态信息') && got.factNote.includes('以官方公告为准')),
        where: notesAll.includes(s.point.scope) && notesAll.includes(s.point.purpose) && notesAll.includes(s.point.source) && notesAll.includes(s.coordNotes) && notesAll.includes('非米级导航') && got.whereCoord.includes(s.lat.toFixed(5) + '°N') && got.whereCoord.includes(s.lon.toFixed(5) + '°E'),
        sources: got.sourceLinks.length >= 1 && got.sourceLinks.every((u) => /^https?:\/\//.test(u)),
      };
      const ok = Object.keys(cond).every((k) => cond[k]);
      report.stationChecks.push({
        index: i + 1, id: s.id, name: s.name, ok, conditions: cond,
        expected: { author: expectedAuthor, title: m.title, source: m.pageUrl, license: m.license, licenseUrl: m.licenseExpected, naturalWidth: m.decoded.width, naturalHeight: m.decoded.height, unconfirmedLicence: unconfirmed, highlights: s.highlights.length, tips: s.tips.length },
        listItem: itemInfo, fields: fieldChecks, evidence: got,
      });
      if (!ok) console.log('STATION FAIL ' + s.id + ' ' + JSON.stringify({ failed: Object.keys(cond).filter((k) => !cond[k]), gotAuthor: got.author, expectedAuthor, gotTitle: got.title, gotSource: got.sourceHref, expectedSource: m.pageUrl, licence: { text: got.licenseText, href: got.licenseHref, plain: got.licensePlain, expected: m.licenseExpected }, warning: got.warningText, fields: Object.keys(fieldChecks).filter((k) => !fieldChecks[k].ok), list: itemInfo, notes: got.whereNotes }).slice(0, 2000));
      await page.screenshot({ path: path.join(SHOTS, 'station-' + String(i + 1).padStart(2, '0') + '-' + s.id + '.png') });
    }
    const failed = report.stationChecks.filter((x) => !x.ok);
    check('20-list-click-title-photo-author-source-licence-content', failed.length === 0 && report.stationChecks.length === 20, {
      passedStations: 20 - failed.length, total: report.stationChecks.length,
      unconfirmedLicenceStations: stops.filter((s) => s.photoMeta.unconfirmed).map((s) => s.id),
      failed: failed.map((x) => ({ id: x.id, failed: Object.keys(x.conditions).filter((k) => !x.conditions[k]), fields: Object.keys(x.fields).filter((k) => !x.fields[k].ok) })),
    });
    await page.close(); await context.close(); closeMode();
  }

  // ------------------------------------------------------------------ e) 收起侧栏后真实平移 / 滚轮缩放 / 右键旋转
  if (WANT('controls')) {
    mode = 'controls';
    const { context, page } = await open('?q=low');
    await page.click('#btn-collapse');
    // 等真实布局过渡结束（SwiftShader 低帧率下固定 1500ms 可能还没走完 .34s 宽度过渡）
    await page.waitForFunction(() => document.getElementById('sidebar').getBoundingClientRect().width < 2, null, { timeout: 30000, polling: 100 });
    await page.waitForFunction(() => !window.__guide.camera().animating, null, { timeout: 60000 });
    await waitFrames(page, 4);
    const collapsed = await page.evaluate(() => {
      const s = window.__guide.state();
      const st = document.getElementById('stage').getBoundingClientRect();
      const sb = document.getElementById('sidebar').getBoundingClientRect();
      const ex = document.getElementById('btn-expand');
      return { sidebarOpen: s.sidebarOpen, stage: { w: st.width, h: st.height }, sidebarWidth: sb.width, expandVisible: !!ex && !ex.hidden };
    });
    check('collapsed-sidebar-state', collapsed.sidebarOpen === false && collapsed.sidebarWidth < 2 && collapsed.stage.w > 1300 && collapsed.expandVisible, collapsed);
    const clip = await page.locator('#stage').boundingBox();
    const x = clip.x + clip.width * 0.75, y = clip.y + clip.height * 0.75;
    const before = await page.evaluate(() => window.__guide.camera());
    await page.mouse.move(x, y); await page.mouse.down();
    for (let i = 1; i <= 14; i++) await page.mouse.move(x - i * 5, y + i * 2);
    await page.mouse.up();
    await waitFrames(page, 6);
    const pan = await page.evaluate(() => window.__guide.camera());
    const panDelta = Math.hypot(pan.tx - before.tx, pan.tz - before.tz);
    check('collapsed-pan', panDelta > 1, { panDelta: +panDelta.toFixed(3), from: { tx: +before.tx.toFixed(3), tz: +before.tz.toFixed(3) }, to: { tx: +pan.tx.toFixed(3), tz: +pan.tz.toFixed(3) } });
    await page.mouse.move(x, y);
    await page.mouse.wheel(0, -450);
    await waitFrames(page, 6);
    const zoom = await page.evaluate(() => window.__guide.camera());
    check('collapsed-wheel', zoom.dist < pan.dist - 1, { before: +pan.dist.toFixed(3), after: +zoom.dist.toFixed(3) });
    await page.mouse.move(x, y, { button: 'right' });
    await page.mouse.down({ button: 'right' });
    for (let i = 1; i <= 12; i++) await page.mouse.move(x + i * 7, y + i * 2, { button: 'right' });
    await page.mouse.up({ button: 'right' });
    await waitFrames(page, 6);
    const rot = await page.evaluate(() => window.__guide.camera());
    check('collapsed-right-rotate', Math.abs(rot.theta - zoom.theta) > 0.05, { thetaBefore: +zoom.theta.toFixed(4), thetaAfter: +rot.theta.toFixed(4) });
    report.controls = { collapsed, pan: { panDelta: +panDelta.toFixed(3), before, after: pan }, zoom: { before: pan.dist, after: zoom.dist }, rotate: { before: zoom.theta, after: rot.theta } };
    await page.close(); await context.close(); closeMode();
  }

  // ------------------------------------------------------------------ f) iframe 子 frame 真实选站 + 翻页
  if (WANT('embed')) {
    mode = 'embed';
    const host = path.join(OUT, 'embed-host.html');
    fs.writeFileSync(host, '<!DOCTYPE html><meta charset="utf-8"><body style="margin:0;background:#111"><iframe id="child" style="width:760px;height:560px;border:0" src="' + pathToFileURL(FILE).href + '?q=low&sidebar=0"></iframe>');
    const context = await browser.newContext({ viewport: { width: 1200, height: 800 }, deviceScaleFactor: 1 });
    const page = await context.newPage();
    observe(page);
    await page.goto(pathToFileURL(host).href, { timeout: 120000 });
    const frame = page.frames().find((f) => f !== page.mainFrame());
    if (!frame) throw new Error('iframe child frame not found');
    await frame.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 120000 });
    await page.waitForTimeout(800);
    const frameCount = page.frames().length;
    await frame.click('#btn-expand');
    await page.waitForTimeout(600);
    await frame.click('[data-tab="list"]');
    const s0 = stops[0], s1 = stops[1];
    const item = frame.locator('.item').filter({ hasText: s0.name }).first();
    await item.scrollIntoViewIfNeeded();
    await item.click({ noWaitAfter: true, timeout: 60000 });
    await frame.waitForFunction((id) => { const d = document.querySelector('#tab-detail .detail'); return !!(d && d.dataset.id === id); }, s0.id, { timeout: 15000 });
    await waitFrames(page, 2);
    const selected = await frame.locator('#tab-detail .detail').getAttribute('data-id');
    const afterSelect = await frame.evaluate(() => window.__guide.state());
    await frame.click('#btn-next');
    await frame.waitForFunction((id) => { const d = document.querySelector('#tab-detail .detail'); const s = window.__guide.state(); return !!(d && d.dataset.id === id && s.index === 1); }, s1.id, { timeout: 15000 });
    await waitFrames(page, 2);
    const nextId = await frame.locator('#tab-detail .detail').getAttribute('data-id');
    const nextState = await frame.evaluate(() => window.__guide.state());
    const nextName = await frame.evaluate(() => { const d = document.querySelector('#tab-detail .detail'); const dn = d ? d.querySelector('.d-name') : null; return dn ? Array.prototype.filter.call(dn.childNodes, (n) => n.nodeType === 3).map((n) => n.textContent).join('').trim() : null; });
    await frame.click('#btn-prev');
    await frame.waitForFunction((id) => { const d = document.querySelector('#tab-detail .detail'); const s = window.__guide.state(); return !!(d && d.dataset.id === id && s.index === 0); }, s0.id, { timeout: 15000 });
    await waitFrames(page, 2);
    const prevId = await frame.locator('#tab-detail .detail').getAttribute('data-id');
    const prevState = await frame.evaluate(() => window.__guide.state());
    const quality = await frame.evaluate(() => window.__guide.size());
    const sidebar = await frame.evaluate(() => ({ open: window.__guide.state().sidebarOpen, width: document.getElementById('sidebar').getBoundingClientRect().width }));
    report.iframe = {
      childFrame: frameCount >= 2, frameCount,
      selectedId: selected, afterSelectIndex: afterSelect.index, afterSelectActive: afterSelect.activeId,
      next: { id: nextId, index: nextState.index, name: nextName, activeId: nextState.activeId },
      prev: { id: prevId, index: prevState.index, activeId: prevState.activeId },
      sidebar, quality: { w: quality.w, h: quality.h, quality: quality.quality, segX: quality.segX },
    };
    check('iframe-real-child-station-and-page-turn', frameCount >= 2 && selected === s0.id && afterSelect.index === 0 && nextId === s1.id && nextState.index === 1 && nextName === s1.name && prevId === s0.id && prevState.index === 0, report.iframe);
    await page.screenshot({ path: path.join(SHOTS, 'iframe.png') });
    await page.close(); await context.close(); closeMode();
  }

  // ------------------------------------------------------------------ g) 390px 真实触控 tap 选站 + 无横向溢出
  if (WANT('mobile')) {
    mode = 'mobile';
    const { context, page } = await open('?q=low', { viewport: { width: 390, height: 844 }, touch: true });
    const cdp = await context.newCDPSession(page);
    const initial = await page.evaluate(() => ({ sidebarOpen: window.__guide.state().sidebarOpen, clientWidth: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth, bodyWidth: document.body.scrollWidth }));
    await page.click('#btn-expand');
    await page.waitForTimeout(700);
    await page.click('[data-tab="list"]');
    const target = stops[9]; // 广济桥
    const item = page.locator('.item').filter({ hasText: target.name }).first();
    await item.scrollIntoViewIfNeeded();
    const box = await item.boundingBox();
    const tx = box.x + box.width / 2, ty = box.y + box.height / 2;
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: tx, y: ty, radiusX: 5, radiusY: 5, force: 1, id: 1 }] });
    await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    await page.waitForFunction((id) => { const d = document.querySelector('#tab-detail .detail'); return !!(d && d.dataset.id === id); }, target.id, { timeout: 15000 });
    await page.waitForTimeout(700);
    const mobile = await page.evaluate(() => {
      const d = document.querySelector('#tab-detail .detail');
      const img = d ? d.querySelector('.d-photo img') : null;
      const sb = document.getElementById('sidebar').getBoundingClientRect();
      const n = document.getElementById('page-notice').getBoundingClientRect();
      const tb = document.querySelector('.tour').getBoundingClientRect();
      return {
        detail: d ? d.dataset.id : null,
        detailName: d ? (() => { const dn = d.querySelector('.d-name'); return dn ? Array.prototype.filter.call(dn.childNodes, (x) => x.nodeType === 3).map((x) => x.textContent).join('').trim() : null; })() : null,
        photoLoaded: !!(img && img.complete && img.naturalWidth >= 400),
        clientWidth: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth, bodyWidth: document.body.scrollWidth,
        sidebar: { left: Math.round(sb.left), right: Math.round(sb.right), width: Math.round(sb.width) },
        notice: { left: Math.round(n.left), right: Math.round(n.right), width: Math.round(n.width) },
        tourBar: { left: Math.round(tb.left), right: Math.round(tb.right) },
        sidebarOpen: window.__guide.state().sidebarOpen,
      };
    });
    const ok = mobile.detail === target.id && mobile.detailName === target.name && mobile.photoLoaded
      && mobile.scrollWidth <= 390 && mobile.bodyWidth <= 390 && mobile.clientWidth === 390
      && mobile.sidebar.right <= 390 && mobile.sidebar.left >= 0 && mobile.notice.right <= 390 && mobile.tourBar.right <= 390 && mobile.tourBar.left >= 0;
    report.mobile = { initial, target: { id: target.id, name: target.name }, tap: { x: +tx.toFixed(1), y: +ty.toFixed(1) }, actual: mobile };
    check('390px-touch-select-and-no-overflow', ok, report.mobile);
    await page.screenshot({ path: path.join(SHOTS, 'mobile.png') });
    await page.close(); await context.close(); closeMode();
  }

  // ------------------------------------------------------------------ d) 冻结动画 + 相机 settled 后两帧像素差异 = 0（Pillow）
  if (WANT('pixels')) {
    mode = 'pixels';
    const { context, page } = await open('?q=low&stop=4');
    await waitSettled(page, 8);
    const beforeFreeze = await page.evaluate(() => ({ camera: window.__guide.camera(), state: window.__guide.state() }));
    await page.evaluate(() => window.__guide.freeze(true));
    await waitFrames(page, 5);
    const frozenState = await page.evaluate(() => ({ frozen: window.__guide.world.frozen, camera: window.__guide.camera() }));
    const a = await page.locator('#gl').screenshot({ path: path.join(OUT, 'frozen-a.png') });
    await waitFrames(page, 8);
    const b = await page.locator('#gl').screenshot({ path: path.join(OUT, 'frozen-b.png') });
    fs.writeFileSync(path.join(OUT, 'frozen-a.png'), a);
    fs.writeFileSync(path.join(OUT, 'frozen-b.png'), b);
    const p = spawnSync(PY, [...PY_ARGS, path.join(ROOT, 'scripts/pixel_diff.py'), path.join(OUT, 'frozen-a.png'), path.join(OUT, 'frozen-b.png'), path.join(OUT, 'pixels-current.json'), sha0], { encoding: 'utf8' });
    let px = {};
    if (p.status !== 0) {
      check('frozen-real-Pillow-difference', false, { error: 'pillow diff failed', status: p.status, stdout: p.stdout, stderr: p.stderr });
    } else {
      px = JSON.parse(fs.readFileSync(path.join(OUT, 'pixels-current.json'), 'utf8'));
      check('frozen-real-Pillow-difference', px.changedPixels === 0 && px.obviousChangedPixels === 0 && px.maxChannelDiff === 0 && px.htmlSha256 === sha0, px);
    }
    report.pixel = { ...px, beforeFreeze, frozenState, cameraSettled: !beforeFreeze.camera.animating };
    await page.close(); await context.close(); closeMode();
  }

  // ------------------------------------------------------------------ b) 可见针柱真实鼠标悬停 + 点击（逐站尝试，记录 attempts）
  if (WANT('pins')) {
    mode = 'pins';
    const { context, page } = await open('?q=low');
    const total = stops.length;
    const results = [];
    for (let i = 0; i < total; i++) {
      const target = stops[i];
      const start = stops[(i + 1) % total];
      // 1) 真实列表点击“起点站”（别站），确保点击前 activeId 为别站
      let st = await snap(page);
      if (!st.sidebarOpen) { await page.click('#btn-expand'); await page.waitForTimeout(650); }
      await page.click('[data-tab="list"]');
      const startItem = page.locator('.item').filter({ hasText: start.name }).first();
      await startItem.scrollIntoViewIfNeeded();
      await startItem.click({ noWaitAfter: true, timeout: 60000 });
      await page.waitForFunction((id) => { const d = document.querySelector('#tab-detail .detail'); return !!(d && d.dataset.id === id); }, start.id, { timeout: 15000 });
      await waitFrames(page, 2);
      const before = await snap(page);
      // 2) 关面板（真实点击收起按钮）
      if (before.sidebarOpen) { await page.click('#btn-collapse'); await page.waitForFunction(() => { const w = document.getElementById('sidebar').getBoundingClientRect().width; return w < 2; }, null, { timeout: 30000, polling: 100 }); await waitFrames(page, 3); }
      const afterCollapse = await page.evaluate(() => ({ sidebarOpen: window.__guide.state().sidebarOpen, activeId: window.__guide.state().activeId, stageW: document.getElementById('stage').clientWidth }));
      // 3) 真实点击“回到全景”复位按钮
      await page.click('#btn-reset');
      await waitSettled(page, 6);
      await page.waitForTimeout(200);
      const attempts = [];
      let ok = false, point = null, elementAtPoint = null, inView = false;
      for (let a = 1; a <= 3 && !ok; a++) {
        if (a > 1) {
          // 有限重试：若上一击选中了别站，相机已飞走；用页内“回到全景”按钮复位后在同一测点重试
          await page.click('#btn-reset');
          await waitSettled(page, 6);
          await page.waitForTimeout(200);
        }
        const m = await page.evaluate((id) => {
          const g = window.__guide;
          const p = g.pin(id);
          const r = document.getElementById('stage').getBoundingClientRect();
          const s = g.state();
          return { pin: p, state: s, stage: { left: r.left, top: r.top, width: r.width, height: r.height }, camera: g.camera() };
        }, target.id);
        point = { x: +(m.stage.left + m.pin.headScreen.x).toFixed(2), y: +(m.stage.top + m.pin.headScreen.y).toFixed(2), localX: m.pin.headScreen.x, localY: m.pin.headScreen.y };
        inView = m.pin.inView;
        const stateAtMeasure = { activeId: m.state.activeId, camera: m.camera, sidebarOpen: m.state.sidebarOpen, stage: m.stage };
        elementAtPoint = await page.evaluate(({ x, y }) => {
          const e = document.elementFromPoint(x, y);
          if (!e) return null;
          return e.tagName + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className ? '.' + e.className.split(' ')[0] : '');
        }, point);
        // 真实鼠标悬停
        await page.mouse.move(point.x, point.y);
        await waitFrames(page, 3);
        const hoverState = await page.evaluate((id) => {
          const g = window.__guide;
          const p = g.pin(id);
          const d = document.querySelector('#tab-detail .detail');
          return { hovered: p.hovered, hover: p.hover, activeId: g.state().activeId, detailId: d ? d.dataset.id : null, camera: g.camera() };
        }, target.id);
        // 真实点击（同一状态、同一测点）
        await page.mouse.down();
        await page.mouse.up();
        let waitErr = null;
        try {
          await page.waitForFunction((id) => { const d = document.querySelector('#tab-detail .detail'); return !!(d && d.dataset.id === id); }, target.id, { timeout: 4000 });
        } catch (_) { waitErr = 'detail-not-target-after-4s'; }
        const after = await page.evaluate((id) => {
          const g = window.__guide;
          const s = g.state();
          const p = g.pin(id);
          const d = document.querySelector('#tab-detail .detail');
          return { activeId: s.activeId, detailId: d ? d.dataset.id : null, detailName: d && d.querySelector('.d-name') ? Array.prototype.filter.call(d.querySelector('.d-name').childNodes, (n) => n.nodeType === 3).map((n) => n.textContent).join('').trim() : null, phase: s.phase, actTarget: p.actTarget, hovered: p.hovered };
        }, target.id);
        ok = after.activeId === target.id && after.detailId === target.id;
        attempts.push({
          attempt: a, point, elementAtPoint, inView, stateAtMeasure,
          hoveredBeforeClick: hoverState.hovered, hoverValue: +Number(hoverState.hover).toFixed(3),
          activeBeforeClick: hoverState.activeId, detailBeforeClick: hoverState.detailId,
          clickedActiveId: after.activeId, detailAfterClick: after.detailId, detailNameAfterClick: after.detailName,
          phaseAfterClick: after.phase, actTargetAfterClick: after.actTarget, ok, waitErr,
        });
      }
      const finalCam = await page.evaluate(() => window.__guide.camera());
      results.push({
        index: i + 1, id: target.id, name: target.name, startId: start.id, startName: start.name,
        beforeActiveId: before.activeId, beforeDetailId: before.detailId, beforeSidebarOpen: before.sidebarOpen,
        afterCollapse, cameraAtReset: await page.evaluate(() => window.__guide.camera()),
        finalCamera: finalCam, inView, point, elementAtPoint, attempts, ok,
      });
      console.log((ok ? 'PIN-OK ' : 'PIN-FAIL ') + (i + 1) + '/' + total + ' ' + target.id + ' attempts=' + attempts.length + ' point=' + JSON.stringify(point) + ' ' + (ok ? '' : JSON.stringify(attempts.map((x) => ({ a: x.attempt, el: x.elementAtPoint, clicked: x.clickedActiveId, detail: x.detailAfterClick, hovered: x.hoveredBeforeClick })))));
      await page.screenshot({ path: path.join(SHOTS, 'pin-' + String(i + 1).padStart(2, '0') + '-' + target.id + '.png') });
    }
    const hits = results.filter((r) => r.ok);
    const lastAttempt = (r) => r.attempts[r.attempts.length - 1];
    const hoveredOk = hits.filter((r) => lastAttempt(r).hoveredBeforeClick === true && lastAttempt(r).clickedActiveId === r.id).length;
    const beforeDifferent = results.every((r) => r.beforeActiveId === r.startId && r.beforeActiveId !== r.id && r.afterCollapse.sidebarOpen === false && r.attempts[0].stateAtMeasure.activeId !== r.id);
    const canvasAtPoint = hits.filter((r) => /^CANVAS/.test(String(lastAttempt(r).elementAtPoint))).length;
    const attemptsTotal = results.reduce((a, r) => a + r.attempts.length, 0);
    report.pinPick = {
      hitCount: hits.length, total: results.length, attemptsTotal, hitIds: hits.map((r) => r.id),
      missed: results.filter((r) => !r.ok).map((r) => ({ id: r.id, name: r.name, attempts: r.attempts.map((x) => ({ attempt: x.attempt, hovered: x.hoveredBeforeClick, clicked: x.clickedActiveId, detail: x.detailAfterClick, elementAtPoint: x.elementAtPoint })) })),
      method: '每站：真实列表点击下一站作为起点站（activeId 为别站）→ 真实点击 #btn-collapse 关面板 → 真实点击 #btn-reset 回全景并等相机 settled → 读取 __guide.pin(id).headScreen 计算页面坐标 → 真实 mouse.move 悬停（校验 hovered）→ 同一坐标真实 mouse.down/up → 校验 activeId 与详情均为目标；失败时用页内复位按钮回全景后在同一测点有限重试（最多 3 次）并记录 attempts',
    };
    report.pinChecks = results.map((r) => ({
      index: r.index, id: r.id, name: r.name, startId: r.startId, ok: r.ok,
      beforeActiveId: r.beforeActiveId, beforeDetailId: r.beforeDetailId, beforeSidebarOpen: r.beforeSidebarOpen, afterCollapse: r.afterCollapse,
      inView: r.inView, point: r.point, elementAtPoint: r.elementAtPoint, attempts: r.attempts,
      finalCamera: r.finalCamera,
    }));
    check('visible-pin-real-hover-click', hits.length >= 1 && beforeDifferent && hoveredOk === hits.length && canvasAtPoint === hits.length, {
      hitCount: hits.length, total: results.length, hitIds: hits.map((r) => r.id), missed: report.pinPick.missed,
      attemptsTotal, hoveredOk, canvasAtPoint, beforeActiveWasDifferentStationAndPanelClosed: beforeDifferent,
      minimumRequiredByStandard: 1,
    });
    await page.close(); await context.close(); closeMode();
  }

  // ------------------------------------------------------------------ c) 自动导览：真实按钮推进 / 暂停冻结 / 20 站结束后 phase done 停止且不回首站
  if (WANT('tour')) {
    mode = 'tour';
    const { context, page } = await open('?q=low&sidebar=0', { viewport: { width: 640, height: 480 } });
    const initial = await snap(page);
    check('tour-initial-idle', initial.index === -1 && !initial.playing && initial.phase === 'idle', { index: initial.index, playing: initial.playing, phase: initial.phase, detail: initial.detail, counter: initial.counter });
    await page.click('#btn-play');
    await page.waitForFunction(() => { const s = window.__guide.state(); const d = document.querySelector('#tab-detail .detail'); return s.index === 0 && s.playing && s.phase === 'dwell' && d && d.dataset.id === 'gztower'; }, null, { timeout: 120000, polling: 200 });
    const arrived = await snap(page);
    check('tour-first-station-real-button-arrival', arrived.index === 0 && arrived.detail === stops[0].id && arrived.detailName === stops[0].name && arrived.playing && arrived.phase === 'dwell', { index: arrived.index, phase: arrived.phase, playing: arrived.playing, detail: arrived.detail, detailName: arrived.detailName, counter: arrived.counter, stopName: arrived.stopName, frames: arrived.frames, avgDt: arrived.avgDt });

    // 暂停：真实点击 #btn-play
    await page.click('#btn-play');
    const atPause = await snap(page);
    await waitFrames(page, 2);
    const pauseA = await snap(page);
    await waitFrames(page, 6);
    const pauseB = await snap(page);
    const delta = camDelta(pauseA.camera, pauseB.camera);
    const pausedOk = !atPause.playing && atPause.phase === 'idle' && !pauseA.playing && !pauseB.playing && pauseA.phase === 'idle' && pauseB.phase === 'idle'
      && pauseA.index === atPause.index && pauseB.index === atPause.index && pauseA.detail === atPause.detail && pauseB.detail === atPause.detail
      && pauseA.progress === 0 && pauseB.progress === 0 && delta < 1e-9 && pauseB.frames > pauseA.frames
      && atPause.btnState === 'false' && atPause.btnText === '继续导览';
    const pauseEvidence = {
      atClick: { index: atPause.index, playing: atPause.playing, phase: atPause.phase, progress: atPause.progress, detail: atPause.detail, btnText: atPause.btnText, btnState: atPause.btnState, counter: atPause.counter },
      after2Frames: { index: pauseA.index, playing: pauseA.playing, phase: pauseA.phase, progress: pauseA.progress, detail: pauseA.detail, detailName: pauseA.detailName, frames: pauseA.frames, progStyle: pauseA.progStyle },
      after8Frames: { index: pauseB.index, playing: pauseB.playing, phase: pauseB.phase, progress: pauseB.progress, detail: pauseB.detail, detailName: pauseB.detailName, frames: pauseB.frames, progStyle: pauseB.progStyle },
      cameraDelta: delta, framesAdvanced: pauseB.frames - pauseA.frames,
      note: 'rAF keeps running while paused; tour index/phase/progress/detail/camera stay frozen',
    };
    check('tour-real-pause-freezes-state-and-view', pausedOk, pauseEvidence);
    report.tour = { initial, arrivedFirst: arrived, pause: pauseEvidence };
    await page.screenshot({ path: path.join(SHOTS, 'tour-paused.png') });

    // 安装记录器后真实点击 #btn-play 恢复并完整播完 20 站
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
          if (s.index === g.stops().length - 1 && !s.playing && s.phase === 'done') rec.done = true;
        }
        const toast = document.getElementById('toast');
        rec.last = { index: s.index, phase: s.phase, playing: s.playing, frames: s.frames, detail, toast: toast ? toast.textContent : null, toastOn: toast ? toast.classList.contains('is-on') : false };
        requestAnimationFrame(loop);
      }
      requestAnimationFrame(loop);
    });
    await page.click('#btn-play');
    const resumeWallStart = Date.now();
    await page.waitForFunction(() => { const s = window.__guide.state(); return !!(window.__tourRec && window.__tourRec.done && !s.playing && s.index === 19 && s.phase === 'done'); }, null, { timeout: 1500000, polling: 400 });
    const resumeWallMs = Date.now() - resumeWallStart;
    const endSnap = await snap(page);
    const rec = await page.evaluate(() => ({ order: window.__tourRec.order, stops: window.__tourRec.stops, events: window.__tourRec.events, last: window.__tourRec.last }));
    await page.waitForTimeout(6000);
    const laterSnap = await snap(page);
    const recLater = await page.evaluate(() => ({ order: window.__tourRec.order, last: window.__tourRec.last, eventsLen: window.__tourRec.events.length }));
    await page.screenshot({ path: path.join(SHOTS, 'tour-final.png') });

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
    const endEv = rec.events.filter((e) => e.index === 19 && e.phase === 'done' && !e.playing).pop();
    const endDwellWallMs = lastDwellEv && endEv ? endEv.t - lastDwellEv.t : null;
    const autoOk = autoAdvance.length === 19 && autoAdvance.every((x) => x.toIndex === x.fromIndex + 1 && x.dwellWallMs > 1000 && x.dwellFrames > 0 && x.nextPlaying === true);
    const toastOk = endSnap.toast === '导览结束 · 已到达最后一站';
    const stopsAtLastAfter6s = laterSnap.index === 19 && !laterSnap.playing && laterSnap.phase === 'done' && laterSnap.detail === stops[stops.length - 1].id && laterSnap.detailName === stops[stops.length - 1].name && recLater.order.length === 20 && JSON.stringify(recLater.order) === JSON.stringify(expectedOrder) && laterSnap.frames > endSnap.frames && rec.order.filter((x) => x === 0).length === 1;
    report.tour = Object.assign(report.tour, {
      resumeWallMs, order: rec.order, stops: rec.stops, events: rec.events, autoAdvance, endDwellWallMs,
      end: endSnap, after6s: laterSnap, orderAfter6s: recLater.order, framesAdvancedAfterEnd: laterSnap.frames - endSnap.frames,
      expectedOrder, orderOk, detailSeqOk, toastOk, autoAdvanceOk: autoOk, stopsAtLastAfter6s,
    });
    check('tour-full-20-station-order-and-detail', orderOk && detailSeqOk, { order: rec.order.map((x) => x + 1), orderOk, detailSeqOk, resumeWallMs, stops: rec.stops.map((s) => ({ i: s.index + 1, id: s.id, name: s.name, counter: s.counter })) });
    check('tour-single-station-auto-advance', autoOk, { count: autoAdvance.length, dwellWallMs: autoAdvance.map((x) => x.dwellWallMs), dwellFrames: autoAdvance.map((x) => x.dwellFrames), edges: autoAdvance.map((x) => x.fromId + '->' + x.toId), endDwellWallMs });
    check('tour-last-station-done-stays-no-wrap', orderOk && rec.order.length === 20 && endSnap.index === 19 && !endSnap.playing && endSnap.phase === 'done' && endSnap.detail === stops[stops.length - 1].id && endSnap.detailName === stops[stops.length - 1].name && toastOk && stopsAtLastAfter6s, {
      end: { index: endSnap.index, phase: endSnap.phase, playing: endSnap.playing, detail: endSnap.detail, detailName: endSnap.detailName, counter: endSnap.counter, btnText: endSnap.btnText, toast: endSnap.toast, toastOn: endSnap.toastOn, frames: endSnap.frames },
      after6s: { index: laterSnap.index, phase: laterSnap.phase, playing: laterSnap.playing, detail: laterSnap.detail, detailName: laterSnap.detailName, frames: laterSnap.frames },
      orderAfter6s: recLater.order.map((x) => x + 1), framesAdvancedAfterEnd: laterSnap.frames - endSnap.frames, endDwellWallMs, noWrapToFirstStation: rec.order.filter((x) => x === 0).length === 1,
    });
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

// ------------------------------------------------------------------ 媒体 / 地理 / 数据审计与需求映射
if (JSON.stringify(report.errors).includes('__none__')) { /* keep */ }
const photoEvidence = stops.map((s) => {
  const m = s.photoMeta;
  return {
    id: s.id, name: s.name, title: m.title, bytes: m.bytes, sha256: m.sha256, decoded: m.decoded, format: m.decoded ? m.decoded.format : null,
    author: m.author, authorRaw: m.artistDisplay || m.artist, license: m.license, licenseUrl: m.licenseExpected || null,
    pageUrl: m.pageUrl, originalUrl: m.originalUrl, source: m.source,
    licenseConfirmedOpen: !m.unconfirmed, unconfirmedLicence: m.unconfirmed, licenceCaution: m.licenceCaution,
    checked: m.checked || null,
    checkedMeans: 'JPEG decode + source metadata + visual/location verification only; NOT distribution authorization or commercial licence clearance',
  };
});
report.media = {
  count: photoEvidence.length,
  unconfirmedLicenceStations: photoEvidence.filter((p) => p.unconfirmedLicence).map((p) => ({ id: p.id, name: p.name, license: p.license, pageUrl: p.pageUrl, originalUrl: p.originalUrl, warning: '授权未确认：公开再利用前须先获得权利人许可。' })),
  checkedMeans: 'photo checked only means visual/location/metadata verification, not distribution authorization',
  visualReviewFile: 'research/photo-visual-review.json',
  selectionRecord: 'data/photos/candidates/selection-record.json',
  evidence: photoEvidence,
};
report.mediaAssertionPolicy = {
  author: 'source artist HTML -> strip tags -> decode HTML entities -> collapse whitespace -> strip leading "User:"; visible author must equal "摄影作者：" + normalized author',
  title: 'exact match against embedded Wikimedia/official title',
  photo: 'img complete, naturalWidth >= 400, natural size equals decoded metadata, data:image/jpeg;base64, alt = station name + 实拍照片',
  source: 'visible .photo-source href equals source page URL (Wikimedia Commons file page or official scenic-area site)',
  licence: 'visible licence text contains source license; license href equals normalized https licenseUrl when present; unconfirmed official photo has no license link and shows 授权未确认 warning',
  content: 'highlights >= 5 and exact match; tips >= 3 and exact match; six facts (bestSeason,duration,hours,ticket,booking,transport) exact label+value; where-notes contain point scope/purpose/source/coordNotes and non-navigation warning',
};
const boundaryAudit = read('research/boundary-audit.json');
const terrainAudit = read('research/terrain-audit.json');
const osmAudit = read('data/geo/display-osm-filter-audit.json');
const osmLayerAudit = read('research/osm-layer-audit.json');
const dataAudit = fs.existsSync(path.join(ROOT, 'research/data-audit.json')) ? read('research/data-audit.json') : null;
report.geography = {
  boundaryAudit: 'research/boundary-audit.json',
  boundary: { provider: 'DataV.GeoAtlas', rawGcj02Retained: true, wgs84Converted: true, province: boundaryAudit.province ? boundaryAudit.province.summary || boundaryAudit.province : undefined, citiesConverted: boundaryAudit.cities ? boundaryAudit.cities.length : undefined },
  terrainAudit: 'research/terrain-audit.json',
  terrain: { provider: terrainAudit.provider, urlTemplate: terrainAudit.urlTemplate, encoding: terrainAudit.encoding, tiles: terrainAudit.tilesDownloaded, grid: { width: terrainAudit.grid.width, height: terrainAudit.grid.height, bboxLonLat: terrainAudit.grid.bboxLonLat, kElev: terrainAudit.grid.kElev, landBase: terrainAudit.grid.landBase, seaFloor: terrainAudit.grid.seaFloor, maxElevationMeters: terrainAudit.grid.maxElevationMetersOnGrid, landPixels: terrainAudit.grid.landPixels, demSha256: terrainAudit.grid.demSha256 } },
  osmAudit: 'data/geo/display-osm-filter-audit.json',
  osmLayerAudit: 'research/osm-layer-audit.json',
  osm: { tilesDownloaded: osmAudit.tilesDownloaded, bboxLonLat: osmAudit.bboxLonLat, zoom: osmAudit.zoom, tileRange: osmAudit.tileRange, layerFeatureTotals: osmAudit.rawFeatureCountsByLayer, requiredLayersPresent: osmAudit.requiredLayersPresent, displayCounts: osmAudit.displayCounts, outsideResidueValidation: osmAudit.outsideResidueValidation, tileJsonVersion: osmLayerAudit.tileJsonVersion, template: osmLayerAudit.template },
  localProvinceInputsOnly: true,
};
report.dataAudit = dataAudit ? { path: 'research/data-audit.json', sha256: dataAudit.sha256 || null, generatedAt: dataAudit.generatedAt || null, sections: dataAudit.sections || Object.keys(dataAudit), inlineAudit: dataAudit.inlineAudit || null, pageWarningTextAudit: dataAudit.pageWarningTextAudit || null } : null;
report.stationCount = stops.length;

const reqChecks = (ids) => ids.map((id) => { const c = report.checks.find((x) => x.id === id); return { id, passed: c ? c.passed : false, mode: c ? c.mode : null }; });
const zeroChecks = report.checks.filter((c) => c.id === 'zero-js-errors' || c.id === 'zero-external-http');
const staticChecks = report.stationChecks;
const pinSummary = report.pinPick || null;
report.requirements = {
  a_list20_content_photo_licence: {
    desc: '20 站真实列表逐一点击，核验标题 / 照片 / 作者 / 来源 / 许可 / 5+ 看点 / 3+ 贴士 / 六项字段 / 代表点说明 / 许可警示',
    checks: reqChecks(['list-20-items-match-stations', '20-list-click-title-photo-author-source-licence-content', 'page-licence-and-dynamic-disclaimers']),
    passedStations: staticChecks.filter((s) => s.ok).length, totalStations: staticChecks.length,
  },
  b_visible_pin_real_hover_click: {
    desc: '可见针柱真实鼠标悬停 + 点击：每站先用真实列表点击别站（activeId 为别站），再真实点击收起面板与回到全景，读取钉头屏幕坐标作为同一状态测点，真实悬停后点击同一坐标；失败用页内复位按钮回全景后在同一点有限重试并记录 attempts',
    checks: reqChecks(['visible-pin-real-hover-click']),
    hitCount: pinSummary ? pinSummary.hitCount : null, total: pinSummary ? pinSummary.total : null, attemptsTotal: pinSummary ? pinSummary.attemptsTotal : null,
    hitIds: pinSummary ? pinSummary.hitIds : [], missed: pinSummary ? pinSummary.missed : [],
  },
  c_auto_tour: {
    desc: '自动导览真实按钮推进、暂停冻结（状态/相机/进度/详情不变）、完整 20 站后 phase done 停止且 6 秒内不回首站',
    checks: reqChecks(['tour-initial-idle', 'tour-first-station-real-button-arrival', 'tour-real-pause-freezes-state-and-view', 'tour-full-20-station-order-and-detail', 'tour-single-station-auto-advance', 'tour-last-station-done-stays-no-wrap', 'tour-sequence-pause-last-stop-no-wrap']),
    resumeWallMs: report.tour ? report.tour.resumeWallMs : null,
    endPhase: report.tour && report.tour.end ? report.tour.end.phase : null,
    after6sPhase: report.tour && report.tour.after6s ? report.tour.after6s.phase : null,
  },
  d_frozen_pixels_zero: {
    desc: '冻结动画并等待相机 settled 后，两帧 #gl 截图用 Pillow 逐像素比较：变化像素 0、明显变化像素（通道差>8）0、最大通道差 0',
    checks: reqChecks(['frozen-real-Pillow-difference']),
    pixel: report.pixel ? { width: report.pixel.width, height: report.pixel.height, pixels: report.pixel.pixels, changedPixels: report.pixel.changedPixels, obviousChangedPixels: report.pixel.obviousChangedPixels, maxChannelDiff: report.pixel.maxChannelDiff, identical: report.pixel.identical, htmlSha256: report.pixel.htmlSha256 } : null,
  },
  e_controls_after_collapse: {
    desc: '收起侧栏后真实鼠标拖动平移、滚轮缩放、右键拖动旋转',
    checks: reqChecks(['collapsed-sidebar-state', 'collapsed-pan', 'collapsed-wheel', 'collapsed-right-rotate']),
    evidence: report.controls ? { panDelta: report.controls.pan.panDelta, zoomDist: [report.controls.zoom.before, report.controls.zoom.after], rotateTheta: [report.controls.rotate.before, report.controls.rotate.after], stage: report.controls.collapsed.stage } : null,
  },
  f_iframe_child_interaction: {
    desc: 'iframe 子 frame 内真实点击展开侧栏、列表选站，并用真实 #btn-next / #btn-prev 按钮翻页',
    checks: reqChecks(['iframe-real-child-station-and-page-turn']),
    evidence: report.iframe || null,
  },
  g_mobile_390_touch: {
    desc: '390px 视口真实 CDP 触控 tap 列表选站，页面与浮层无横向溢出',
    checks: reqChecks(['390px-touch-select-and-no-overflow']),
    evidence: report.mobile ? report.mobile.actual : null,
  },
  h_zero_errors_zero_external_http: {
    desc: '全部模式运行时 JS 错误 0、外部 HTTP(S) 请求 0',
    checks: zeroChecks.map((c) => ({ id: c.id, passed: c.passed, mode: c.mode })),
    passed: zeroChecks.length > 0 && zeroChecks.every((c) => c.passed),
    jsErrorCount: report.errors.length, externalHttpRequestCount: report.externalHttp.length, dataUrlFailures: report.dataUrlFailures.length,
  },
};

const shaFinal = shaOf();
const failedChecks = report.checks.filter((c) => !c.passed);
const passed = RUN_ALL && !report.exception && report.checks.length > 0 && failedChecks.length === 0 && shaFinal === sha0 && manifest.sha256 === sha0;
report.pass = passed;
report.status = passed ? 'passed' : 'failed';
report.summary = {
  pass: passed, passed: passed, status: report.status, totalChecks: report.checks.length, passedChecks: report.checks.length - failedChecks.length, failedChecks: failedChecks.map((c) => ({ id: c.id, mode: c.mode })),
  stationCount: stops.length, stationsPassed: staticChecks.filter((s) => s.ok).length, pinHitCount: pinSummary ? pinSummary.hitCount : null, pinTotal: pinSummary ? pinSummary.total : null, pinAttemptsTotal: pinSummary ? pinSummary.attemptsTotal : null,
  htmlPath: 'dist/guangdong-3d-travel-map.html', htmlBytes: bytes0, htmlSha256AtStart: sha0, htmlSha256AtEnd: shaFinal, manifestSha256: manifest.sha256, fileUnchangedDuringRun: shaFinal === sha0, manifestMatchesHtml: manifest.sha256 === sha0,
  jsErrors: report.errors.length, externalHttpRequests: report.externalHttp.length, dataUrlFailures: report.dataUrlFailures.length,
};
const histFiles = fs.readdirSync(HIST).filter((f) => /^report-before-|^verification-summary-before-|^final-run-|^failure-/.test(f)).map((f) => 'verify/failed-history/' + f);
report.retainedFailures = histFiles;

if (RUN_ALL) {
  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  for (const pair of [['verify/report.json', 'report-before-' + stamp + '.json'], ['verify/verification-summary.json', 'verification-summary-before-' + stamp + '.json']]) {
    const p = path.join(ROOT, pair[0]);
    if (fs.existsSync(p)) {
      const prev = JSON.parse(fs.readFileSync(p, 'utf8'));
      if (prev.html && prev.html.sha256 !== sha0) fs.copyFileSync(p, path.join(HIST, pair[1]));
      else if (!prev.pass) fs.copyFileSync(p, path.join(HIST, pair[1]));
    }
  }
  report.retainedFailures = fs.readdirSync(HIST).filter((f) => /^report-before-|^verification-summary-before-|^final-run-|^failure-/.test(f)).map((f) => 'verify/failed-history/' + f);
  fs.writeFileSync(path.join(OUT, 'report.json'), JSON.stringify(report, null, 2));
  const summary = {
    schemaVersion: 2, when: report.when, project: 'guangdong-guide',
    html: report.html, manifestSha256: manifest.sha256, pass: passed, status: report.status,
    summary: report.summary, requirements: report.requirements, stationCount: stops.length,
    checks: report.checks.map((c) => ({ id: c.id, passed: c.passed, mode: c.mode })),
    stationChecks: report.stationChecks.map((s) => ({ index: s.index, id: s.id, name: s.name, ok: s.ok, failedConditions: Object.keys(s.conditions).filter((k) => !s.conditions[k]) })),
    pinPick: report.pinPick ? { hitCount: report.pinPick.hitCount, total: report.pinPick.total, attemptsTotal: report.pinPick.attemptsTotal, hitIds: report.pinPick.hitIds, missed: report.pinPick.missed, method: report.pinPick.method } : null,
    tour: report.tour ? { resumeWallMs: report.tour.resumeWallMs, order: report.tour.order, orderOk: report.tour.orderOk, detailSeqOk: report.tour.detailSeqOk, autoAdvanceOk: report.tour.autoAdvanceOk, autoAdvance: report.tour.autoAdvance, endDwellWallMs: report.tour.endDwellWallMs, end: report.tour.end, after6s: report.tour.after6s, toastOk: report.tour.toastOk, pause: report.tour.pause } : null,
    pixel: report.pixel ? { width: report.pixel.width, height: report.pixel.height, pixels: report.pixel.pixels, changedPixels: report.pixel.changedPixels, obviousChangedPixels: report.pixel.obviousChangedPixels, maxChannelDiff: report.pixel.maxChannelDiff, identical: report.pixel.identical, htmlSha256: report.pixel.htmlSha256 } : null,
    controls: report.controls ? { collapsed: report.controls.collapsed, pan: report.controls.pan, zoom: report.controls.zoom, rotate: report.controls.rotate } : null,
    iframe: report.iframe || null, mobile: report.mobile || null,
    media: { count: report.media.count, unconfirmedLicenceStations: report.media.unconfirmedLicenceStations, checkedMeans: report.media.checkedMeans, failedStations: report.stationChecks.filter((s) => !s.ok).map((s) => s.id) },
    geography: report.geography, dataAudit: report.dataAudit,
    errors: report.errors, externalHttpRequests: report.externalHttp.length, dataUrlFailures: report.dataUrlFailures,
    retainedFailures: report.retainedFailures,
    evidencePaths: ['dist/guangdong-3d-travel-map.html', 'build/build-manifest.json', 'verify/report.json', 'verify/verification-summary.json', 'verify/pixels-current.json', 'verify/frozen-a.png', 'verify/frozen-b.png', 'verify/embed-host.html', 'research/data-audit.json'].concat(report.retainedFailures),
  };
  fs.writeFileSync(path.join(OUT, 'verification-summary.json'), JSON.stringify(summary, null, 2));
  fs.writeFileSync(path.join(HIST, 'final-run-' + stamp + '.json'), JSON.stringify(report, null, 2));
  console.log('FINAL SUMMARY ' + JSON.stringify({ pass: passed, status: report.status, sha256: shaFinal, bytes: bytes0, checks: report.checks.length, failed: failedChecks.map((c) => c.id + '@' + c.mode), stationFailed: report.stationChecks.filter((s) => !s.ok).map((s) => s.id), pinHit: pinSummary ? pinSummary.hitCount + '/' + pinSummary.total : null, pinAttempts: pinSummary ? pinSummary.attemptsTotal : null, exception: report.exception ? report.exception.message : null }));
} else {
  const partial = {
    when: report.when, html: report.html, manifest: report.manifest, mode: report.mode, pass: false,
    checks: report.checks, stationChecks: report.stationChecks, pinPick: report.pinPick || null, pinChecks: report.pinChecks || [],
    errors: report.errors, externalHttp: report.externalHttp, dataUrlFailures: report.dataUrlFailures,
    exception: report.exception || null, tour: report.tour || null, pixel: report.pixel || null, iframe: report.iframe || null, mobile: report.mobile || null, controls: report.controls || null,
  };
  fs.writeFileSync(path.join(OUT, 'partial-' + ARGS.join('-') + '.json'), JSON.stringify(partial, null, 2));
  const failedPartial = report.checks.filter((c) => !c.passed);
  console.log('PARTIAL SUMMARY ' + JSON.stringify({ mode: report.mode, sha256: sha0, checks: report.checks.length, failed: failedPartial.map((c) => c.id + '@' + c.mode), pinHit: report.pinPick ? report.pinPick.hitCount + '/' + report.pinPick.total : null, exception: report.exception ? report.exception.message : null }));
  if (report.exception || failedPartial.length) process.exitCode = 1;
}
if (RUN_ALL && !passed) process.exitCode = 1;
