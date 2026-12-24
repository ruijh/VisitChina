// 验收流程 A：桌面主流程（数据/20站列表/针柱悬停点击/导览/冻结帧/收起侧栏）
export const waitCond = async (target, fn, timeout, interval, arg) => {
  timeout = timeout || 15000; interval = interval || 150; const t0 = Date.now();
  while (Date.now() - t0 < timeout) {
    try { if (await target.evaluate(fn, arg)) return true; } catch (e) { /* 页面切换中 */ }
    await new Promise((r) => setTimeout(r, interval));
  }
  return false;
};

export async function runDesktopFlows(ctx) {
  const { report, check, sleep, ROOT, VERIFY, CHROME, URL_MAIN, attach, issues } = ctx;
  const path = ctx.path, fs = ctx.fs, puppeteer = ctx.puppeteer, execFileSync = ctx.execFileSync, pathToFileURL = ctx.pathToFileURL;
  const shot = async (page, name) => { const fp = path.join(VERIFY, name); await page.screenshot({ path: fp }); report.screenshots.push(name); return fp; };
  const waitCam = (page, full, timeout) => waitCond(page, (f) => { const m = window.__hainanMap; if (!m) return false; const s = m.state(); return f ? (s.settled === true && s.cam.settled === true) : s.cam.settled === true; }, timeout || 20000, 150, !!full);

  const browser = await puppeteer.launch({ executablePath: CHROME, headless: 'new', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--window-size=1440,900', '--allow-file-access-from-files', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows'] });
  ctx.browser = browser;
  report.chrome = await browser.version();

  const page = await browser.newPage(); attach(page);
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  await page.goto(URL_MAIN, { waitUntil: 'load', timeout: 180000 });
  await page.waitForFunction('window.__hainanMap && window.__hainanMap.ready', { timeout: 180000 });
  await sleep(2000);
  await waitCond(page, () => { const s = window.__hainanMap.state(); return s.cam.settled && s.frames > 5; }, 30000, 200);
  await shot(page, 'overview.png');

  // ---- 浏览器侧数据核查
  const main = await page.evaluate(async () => {
    const m = window.__hainanMap; const s = m.state(); const A = window.__HAINAN_DATA__.attractions;
    const nat = [];
    for (const a of A) {
      const im = new Image();
      nat.push(await new Promise((res) => { im.onload = () => res({ id: a.id, nw: im.naturalWidth, nh: im.naturalHeight }); im.onerror = () => res({ id: a.id, nw: 0, nh: 0 }); im.src = a.photo.src; }));
    }
    const g = document.getElementById('license-global'); const gr = g ? g.getBoundingClientRect() : null;
    return { stops: m.stops.map((x) => x.id), names: m.stops.map((x) => x.name), gpu: m.gpu, quality: m.quality, frames: s.frames, W: s.W, H: s.H, activeId: s.activeId, photo: m.photo(), license: m.licenseInfo(), photos: m.photos(), nat, globalRect: gr ? { w: gr.width, h: gr.height, l: gr.left, t: gr.top } : null, globalVisibleCss: g ? getComputedStyle(g).display !== 'none' && getComputedStyle(g).visibility !== 'hidden' && getComputedStyle(g).opacity !== '0' : false };
  });
  report.main = { stops: main.stops, gpu: main.gpu, quality: main.quality, framesAtStart: main.frames, W: main.W, H: main.H, license: main.license, photo0: main.photo };
  report.data.embeddedNatural = main.nat;
  check('data.stops20Unique', main.stops.length === 20 && new Set(main.stops).size === 20 && main.stops.join(',') === ctx.ids.join(','));
  check('data.embeddedDecode>=400', main.nat.length === 20 && main.nat.every((x) => x.nw >= 400 && x.nh >= 400), main.nat.filter((x) => x.nw < 400 || x.nh < 400));
  check('data.checkedAll20', main.license.checkedCount === 20 && main.photos.length === 20 && main.photos.every((p) => p.checked === true && p.checkedScope && p.visualEvidence && p.author && p.license && /^https?:\/\//.test(p.sourcePage) && p.sourcePage.indexOf('commons.wikimedia.org') > 0));
  check('data.unconfirmedLicensesConsistent', JSON.stringify(main.license.unconfirmedLicenses.slice().sort()) === JSON.stringify(ctx.unconfirmed.slice().sort()) && main.license.globalVisible === true && main.globalVisibleCss === true && main.globalRect.w > 100 && main.globalRect.h > 10 && main.globalRect.l >= 0 && main.license.globalText.indexOf('未确认开放许可') >= 0, { lic: main.license, rect: main.globalRect });
  check('data.firstDetailAttribution', main.photo.hasImg && main.photo.loaded && main.photo.inline && main.photo.w >= 400 && main.photo.caption.indexOf('作者：') >= 0 && main.photo.warn === false, main.photo.caption.slice(0, 120));
  const objkind = await page.evaluate(() => { const el = document.querySelector('#view-detail .objkind'); const dyn = document.querySelector('#view-detail .dyn-note'); const ln = document.querySelector('#view-detail .license-note'); return { obj: el ? el.textContent : '', dyn: dyn ? dyn.textContent : '', ln: ln ? ln.textContent : '' }; });
  check('data.uiRepresentativePointAndDisclaimer', objkind.obj.indexOf('代表点类型') >= 0 && objkind.obj.indexOf('非精确') >= 0 && objkind.dyn.indexOf('以官方当日公告为准') >= 0 && objkind.ln.indexOf('核验') >= 0, objkind);
  const creditsText = await page.evaluate(() => document.getElementById('credits').textContent);
  check('data.uiCreditsVisible', creditsText.length > 30 && creditsText.indexOf('以官方当日公告为准') >= 0 && creditsText.indexOf('代表点') >= 0, creditsText.slice(0, 160));

  // ---- 20 站列表逐一点击（真实鼠标）
  await page.click('#panel .tabs button[data-tab="list"]'); await sleep(400);
  const listCount = await page.$$eval('#view-list .item', (els) => els.length);
  check('stationsList.count20', listCount === 20, listCount);
  for (const id of ctx.ids) {
    await page.click('#panel .tabs button[data-tab="list"]'); await sleep(120);
    const sel = '#view-list .item[data-id="' + id + '"]';
    const el = await page.$(sel);
    const rec = { id, clicked: false, active: null, activeOk: false, photoId: null, photoLoaded: false, photoW: 0, photoInline: false };
    if (el) {
      await el.evaluate((e) => e.scrollIntoView({ block: 'center' })); await sleep(140);
      const box = await el.boundingBox();
      if (box) { await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2); await sleep(60); await page.mouse.down(); await sleep(50); await page.mouse.up(); rec.clicked = true; }
    }
    const okA = await waitCond(page, (sid) => { const m = window.__hainanMap; const s = m.state(); const p = m.photo(); return s.activeId === sid && p.id === sid; }, 6000, 120, id);
    const loaded = await waitCond(page, (sid) => { const m = window.__hainanMap; const p = m.photo(); return p.id === sid && p.loaded === true; }, 12000, 150, id);
    const info = await page.evaluate((sid) => { const m = window.__hainanMap; const s = m.state(); const p = m.photo(); return { activeId: s.activeId, panelOpen: s.panelOpen, photoId: p.id, loaded: p.loaded, w: p.w, h: p.h, inline: p.inline, caption: p.caption.slice(0, 180), name: (m.stops.find((x) => x.id === sid) || {}).name || '' }; }, id);
    Object.assign(rec, { name: info.name, active: info.activeId, activeOk: okA, panelOpen: info.panelOpen, photoId: info.photoId, photoLoaded: loaded && info.loaded, photoW: info.w, photoH: info.h, photoInline: info.inline, caption: info.caption });
    report.stations.push(rec);
    if (id === ctx.ids[0]) await shot(page, 'picked.png');
  }
  const stationsPassed = report.stations.filter((s) => s.clicked && s.activeOk && s.photoLoaded && s.photoW >= 400 && s.photoInline && s.panelOpen !== false).length;
  report.stationsPassed = stationsPassed;
  check('stationsList.all20ClickedAndPhoto', stationsPassed === 20, report.stations.filter((s) => !(s.clicked && s.activeOk && s.photoLoaded && s.photoW >= 400)).map((s) => s.id));

  // ---- 真实针柱悬停 + 点击（≥2 站）
  await page.evaluate(() => window.__hainanMap.freeze(true));
  const fr0 = await waitCam(page, true, 25000);
  check('pin.frozenSettled', fr0);
  const targets = ['nanshan', 'wuzhishan'];
  const pinResults = [];
  for (const target of targets) {
    const res = { target, attempts: [], ok: false };
    await page.evaluate((id) => { const m = window.__hainanMap; const p = m.pin(id); if (!p) return; m.setCamera({ target: [p.x, p.ground + p.height * 0.6, p.z], dist: 40, theta: -0.35, phi: 0.98 }); }, target);
    await waitCam(page, true, 25000);
    let hit = false;
    for (let a = 0; a < 6 && !hit; a++) {
      if (a > 0) {
        await page.evaluate((o) => window.__hainanMap.setCamera({ theta: -0.35 + o.dt, phi: 0.98 + o.dp }), { dt: (a % 2 ? 1 : -1) * 0.1 * a, dp: 0.025 * a });
        await waitCam(page, true, 18000); await sleep(150);
      }
      const pin = await page.evaluate((id) => { const m = window.__hainanMap; const p = m.pin(id); return p && p.screen ? { x: p.screen.x, y: p.screen.y } : null; }, target);
      if (!pin) { res.attempts.push({ attempt: a + 1, error: 'pin screen null' }); continue; }
      const before = await page.evaluate(() => window.__hainanMap.state().activeId);
      const cx = +pin.x.toFixed(1), cy = +pin.y.toFixed(1);
      await page.mouse.move(cx, cy); await sleep(380);
      const hov = await page.evaluate((o) => { const m = window.__hainanMap; const s = m.state(); return { hoverId: s.hoverId, pointing: document.getElementById('gl').classList.contains('pointing'), pick: m.pickAt(o.cx, o.cy) }; }, { cx, cy });
      const att = { attempt: a + 1, x: cx, y: cy, beforeActive: before, beforeActiveIsOther: before !== target, hoverId: hov.hoverId, pointing: hov.pointing, pickAt: hov.pick, clicked: false };
      if (hov.hoverId === target && hov.pointing && hov.pick === target && before !== target) {
        await page.mouse.down(); await sleep(70); await page.mouse.up(); await sleep(650);
        const loaded = await waitCond(page, (id) => { const m = window.__hainanMap; const p = m.photo(); return p.id === id && p.loaded === true; }, 10000, 150, target);
        const after = await page.evaluate((id) => { const m = window.__hainanMap; const s = m.state(); const p = m.photo(); return { activeId: s.activeId, panelOpen: s.panelOpen, photoId: p.id, loaded: p.loaded, w: p.w, inline: p.inline, caption: p.caption.slice(0, 160) }; }, target);
        att.clicked = true; att.after = after; att.loaded = loaded;
        res.beforeActive = before; res.hoverId = hov.hoverId; res.pointing = hov.pointing; res.pickAt = hov.pick; res.after = after; res.loaded = loaded;
        if (after.activeId === target && after.panelOpen === true) { hit = true; res.ok = true; }
      }
      res.attempts.push(att);
      if (!hit) { await page.mouse.move(24, 320); await sleep(220); }
    }
    res.attemptsUsed = res.attempts.length;
    res.attemptsWithinLimit = res.attempts.length >= 1 && res.attempts.length <= 6;
    if (hit) {
      await shot(page, 'pinned_' + target + '.png');
      await page.click('#btn-close'); await sleep(500);
      const closed = await page.evaluate(() => { const m = window.__hainanMap; const s = m.state(); const r = document.getElementById('reopen'); const rr = r.getBoundingClientRect(); return { panelOpen: s.panelOpen, reopenShown: r.classList.contains('show'), reopenVisible: rr.width > 0 && rr.height > 0 }; });
      await page.click('#btn-reset'); await sleep(350);
      const settledAfterReset = await waitCam(page, true, 30000);
      const ar = await page.evaluate(() => { const m = window.__hainanMap; const s = m.state(); return { activeId: s.activeId, panelOpen: s.panelOpen, tourOn: s.tour.on, cam: s.cam, settled: s.settled, viewOffset: s.viewOffset }; });
      res.closed = closed; res.settledAfterReset = settledAfterReset;
      res.afterReset = { activeId: ar.activeId, panelOpen: ar.panelOpen, tourOn: ar.tourOn, dist: ar.cam.dist, target: ar.cam.target, settled: ar.settled, viewOffset: ar.viewOffset };
      res.closeResetOk = closed.panelOpen === false && closed.reopenShown === true && closed.reopenVisible === true && settledAfterReset === true && ar.settled === true && ar.cam.dist > 70 && ar.tourOn === false;
      await shot(page, 'pin_reset_' + target + '.png');
      await page.click('#reopen'); await sleep(350);
      res.reopenSettled = await waitCam(page, true, 25000);
    }
    pinResults.push(res);
  }
  report.pinHoverClick = pinResults;
  const pinHits = pinResults.filter((p) => p.ok);
  report.pinPicksTested = pinResults.length; report.pinPicksHit = pinHits.length;
  check('pinHoverClick.2StationsRealHoverClick', pinResults.length >= 2 && pinHits.length >= 2 && pinHits.every((p) => p.hoverId === p.target && p.pointing === true && p.beforeActive !== p.target && p.after && p.after.activeId === p.target && p.attemptsWithinLimit), pinResults.map((p) => ({ t: p.target, ok: p.ok, tries: p.attemptsUsed, hov: p.hoverId })));
  check('pinHoverClick.closeResetSettled', pinHits.length >= 2 && pinHits.every((p) => p.closeResetOk === true && p.reopenSettled === true), pinHits.map((p) => ({ t: p.target, close: p.closeResetOk, reopen: p.reopenSettled, reset: p.afterReset })));

  // ---- 导览：推进 / 暂停冻结 / 冻结帧 / 恢复 / 末站 done 不回首
  const tour = {};
  await page.evaluate(() => window.__hainanMap.freeze(false)); await sleep(300);
  await page.evaluate(() => window.__hainanMap.goto(0)); await sleep(300);
  await page.click('#btn-reset'); await waitCond(page, () => window.__hainanMap.state().cam.settled === true, 25000, 150);
  await page.click('#t-play'); await sleep(500);
  const tStart = await page.evaluate(() => { const s = window.__hainanMap.state(); return { tour: s.tour, activeId: s.activeId, btn: document.getElementById('t-play').textContent }; });
  tour.started = tStart; tour.startedOk = tStart.tour.on === true && tStart.tour.paused === false && tStart.tour.index === 0;
  const tAdv0 = Date.now();
  let lastIdx = 0; const order = []; let advanced = false;
  while (Date.now() - tAdv0 < 55000) {
    const t = await page.evaluate(() => window.__hainanMap.state().tour);
    if (order[order.length - 1] !== t.index) order.push(t.index);
    if (t.index !== lastIdx) lastIdx = t.index;
    if (t.index >= 2) { advanced = true; break; }
    await sleep(250);
  }
  tour.advanced = advanced; tour.advanceMs = Date.now() - tAdv0; tour.indexOrder = order.slice(0, 6); tour.indexReached = lastIdx;
  await page.click('#t-play'); await sleep(500);
  const p1 = await page.evaluate(() => { const s = window.__hainanMap.state(); return { tour: s.tour, activeId: s.activeId, btn: document.getElementById('t-play').textContent, cam: s.cam }; });
  await sleep(2600);
  const p2 = await page.evaluate(() => { const s = window.__hainanMap.state(); return { tour: s.tour, activeId: s.activeId }; });
  tour.paused = p1.tour.paused === true && p2.tour.paused === true;
  tour.pausedStable = p2.tour.index === p1.tour.index && Math.abs(p2.tour.t - p1.tour.t) < 0.02 && p2.activeId === p1.activeId;
  tour.pauseSnap = { before: p1.tour, after: p2.tour, btn: p1.btn };
  // 冻结帧逐像素差分
  await page.evaluate(() => window.__hainanMap.freeze(true)); await sleep(200);
  const frSettled = await waitCam(page, true, 25000);
  await sleep(1600);
  const fa = await shot(page, 'freeze_a.png'); await sleep(3200); const fb = await shot(page, 'freeze_b.png');
  let pd = {}; try { pd = JSON.parse(execFileSync('python', [path.join(ROOT, 'scripts', 'pixel_diff.py'), fa, fb, '30'], { encoding: 'utf8' }).trim()); } catch (e) { pd = { error: String(e.message || e).slice(0, 200) }; }
  const p3 = await page.evaluate(() => { const s = window.__hainanMap.state(); return { tour: s.tour, activeId: s.activeId, cam: s.cam, settled: s.settled }; });
  tour.frozen = { settled: frSettled, pixels: pd, changed: pd.changed, stateStable: p3.tour.index === p1.tour.index && p3.activeId === p1.activeId && Math.abs(p3.tour.t - p1.tour.t) < 0.02 && p3.settled === true };
  // 恢复
  await page.evaluate(() => window.__hainanMap.freeze(false)); await sleep(300);
  await page.click('#t-play'); await sleep(550);
  const r1 = await page.evaluate(() => { const s = window.__hainanMap.state(); return { tour: s.tour, btn: document.getElementById('t-play').textContent }; });
  const resumedMove = await waitCond(page, () => { const t = window.__hainanMap.state().tour; return t.on === true && t.paused === false && (t.index > 0 || t.t > 0.3); }, 12000, 200);
  tour.resumed = r1.tour.on === true && r1.tour.paused === false && resumedMove; tour.resumeSnap = r1;
  // 末站
  await page.evaluate(() => window.__hainanMap.goto(19)); await sleep(350);
  const g19 = await page.evaluate(() => { const s = window.__hainanMap.state(); return { tour: s.tour, activeId: s.activeId }; });
  const doneOk = await waitCond(page, () => { const s = window.__hainanMap.state(); return s.tour.on === false && s.tour.phase === 'done' && s.tour.index === 19; }, 50000, 250);
  const doneSnap = await page.evaluate(() => { const s = window.__hainanMap.state(); return { tour: s.tour, activeId: s.activeId, cam: s.cam, btn: document.getElementById('t-play').textContent }; });
  await sleep(4500);
  const doneLater = await page.evaluate(() => { const s = window.__hainanMap.state(); return { tour: s.tour, activeId: s.activeId, cam: s.cam }; });
  tour.last = { gotoIndex: g19.tour.index, doneOk, doneSnap, doneLater, noWrapBack: doneLater.tour.index === 19 && doneLater.tour.phase === 'done' && doneLater.tour.on === false && doneLater.activeId === ctx.ids[19] && Math.abs(doneLater.cam.dist - doneSnap.cam.dist) < 0.02 && doneLater.cam.dist < 110 };
  await shot(page, 'last_done.png');
  report.tour = tour;
  check('tour.playAdvancePauseFreezeResume', tour.startedOk === true && tour.advanced === true && tour.paused === true && tour.pausedStable === true && tour.resumed === true, { started: tour.startedOk, advanced: tour.advanced, paused: tour.paused, stable: tour.pausedStable, resumed: tour.resumed, order: tour.indexOrder });
  check('tour.frozenFramePixelDiffZero', frSettled === true && pd.changed === 0 && tour.frozen.stateStable === true, pd);
  check('tour.lastStationDoneNoWrapBack', doneOk === true && tour.last.noWrapBack === true, { doneSnap: doneSnap.tour, later: doneLater.tour, dist: doneLater.cam.dist });

  // ---- 收起侧栏后真实平移/滚轮缩放/右键旋转
  await page.evaluate(() => window.__hainanMap.freeze(true)); await sleep(300);
  let s0 = await page.evaluate(() => window.__hainanMap.state());
  if (s0.panelOpen) { await page.click('#btn-close'); await sleep(450); }
  const col0 = await waitCam(page, true, 25000);
  const c0 = await page.evaluate(() => { const s = window.__hainanMap.state(); return { panelOpen: s.panelOpen, cam: s.cam, settled: s.settled, W: s.W, H: s.H }; });
  await page.mouse.move(700, 430); await sleep(80); await page.mouse.down(); await sleep(60); await page.mouse.move(748, 448, { steps: 4 }); await page.mouse.move(796, 466, { steps: 4 }); await sleep(60); await page.mouse.up(); await sleep(200);
  const panSettled = await waitCam(page, true, 15000);
  const c1 = await page.evaluate(() => { const s = window.__hainanMap.state(); return { cam: s.cam, settled: s.settled }; });
  await page.mouse.move(720, 430); await sleep(120); await page.mouse.wheel({ deltaY: -260 }); await sleep(250);
  const zoomSettled = await waitCam(page, true, 15000);
  const c2 = await page.evaluate(() => { const s = window.__hainanMap.state(); return { cam: s.cam, settled: s.settled }; });
  await page.mouse.move(720, 430); await sleep(80); await page.mouse.down({ button: 'right' }); await sleep(60); await page.mouse.move(772, 446, { steps: 4 }); await page.mouse.move(824, 460, { steps: 4 }); await sleep(60); await page.mouse.up({ button: 'right' }); await sleep(250);
  const rotSettled = await waitCam(page, true, 15000);
  const c3 = await page.evaluate(() => { const s = window.__hainanMap.state(); return { cam: s.cam, settled: s.settled }; });
  const panDelta = Math.hypot(c1.cam.target[0] - c0.cam.target[0], c1.cam.target[2] - c0.cam.target[2]);
  const rotDelta = Math.abs(c3.cam.theta - c2.cam.theta), phiDelta = Math.abs(c3.cam.phi - c2.cam.phi);
  const collapsed = { closed: c0.panelOpen === false, settled0: col0, c0: c0.cam, c1: c1.cam, c2: c2.cam, c3: c3.cam, panDelta, panSettled, panOk: panSettled === true && panDelta > 1, zoomBefore: c1.cam.dist, zoomAfter: c2.cam.dist, zoomSettled, zoomOk: zoomSettled === true && c2.cam.dist < c1.cam.dist * 0.95, rotationBefore: c2.cam.theta, rotationAfter: c3.cam.theta, rotationDelta: rotDelta, phiDelta, rotSettled, rotateOk: rotSettled === true && (rotDelta > 0.05 || phiDelta > 0.03) };
  await page.click('#reopen'); await sleep(400);
  const reopenSettled = await waitCam(page, true, 25000);
  collapsed.reopenSettled = reopenSettled; collapsed.reopen = reopenSettled === true && (await page.evaluate(() => window.__hainanMap.state().panelOpen === true));
  report.collapsed = collapsed;
  check('collapsed.panZoomRotateRealInput', collapsed.closed === true && collapsed.panOk === true && collapsed.zoomOk === true && collapsed.rotateOk === true && collapsed.reopen === true, { closed: collapsed.closed, panDelta, zoomBefore: collapsed.zoomBefore, zoomAfter: collapsed.zoomAfter, rotDelta, phiDelta, reopen: collapsed.reopen });
  report.desktopScreens = report.screenshots.length;
  return page;
}
