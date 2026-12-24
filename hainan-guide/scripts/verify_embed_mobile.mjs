// 验收流程 B：iframe 嵌入（真实点击/拖动）+ 390px 触控
export async function runEmbedAndMobile(ctx) {
  const { report, check, sleep, ROOT, VERIFY, HTML, URL_MAIN, attach } = ctx;
  const path = ctx.path, fs = ctx.fs, pathToFileURL = ctx.pathToFileURL, browser = ctx.browser;
  const waitCond = async (target, fn, timeout, interval, arg) => {
    timeout = timeout || 15000; interval = interval || 150; const t0 = Date.now();
    while (Date.now() - t0 < timeout) { try { if (await target.evaluate(fn, arg)) return true; } catch (e) {} await new Promise((r) => setTimeout(r, interval)); }
    return false;
  };
  const shot = async (page, name) => { const fp = path.join(VERIFY, name); await page.screenshot({ path: fp }); report.screenshots.push(name); return fp; };

  // ---------------- iframe 嵌入
  const embed = path.join(VERIFY, 'embed_test.html');
  fs.writeFileSync(embed, '<!DOCTYPE html><html><head><meta charset="utf-8"><title>hainan embed test</title></head><body style="margin:0;background:#0a1622"><iframe id="f" title="海南3D地图" src="../dist/hainan-3d-travel-map.html" style="position:absolute;left:30px;top:20px;width:1100px;height:740px;border:0"></iframe></body></html>', 'utf8');
  const ipage = await browser.newPage(); attach(ipage);
  await ipage.setViewport({ width: 1280, height: 820, deviceScaleFactor: 1 });
  await ipage.goto(pathToFileURL(embed).href, { waitUntil: 'load', timeout: 180000 });
  let frame = null;
  for (let i = 0; i < 80 && !frame; i++) {
    const f = ipage.frames().find((x) => x !== ipage.mainFrame() && x.url().indexOf('hainan-3d-travel-map.html') >= 0);
    if (f) { try { if (await f.evaluate(() => !!(window.__hainanMap && window.__hainanMap.ready))) frame = f; } catch (e) {} }
    if (!frame) await sleep(500);
  }
  const iframe = { ready: !!frame };
  if (frame) {
    await sleep(1500);
    const fInfo = await frame.evaluate(() => { const m = window.__hainanMap; const s = m.state(); const cv = document.getElementById('gl'); const r = cv.getBoundingClientRect(); return { stops: m.stops.length, activeId: s.activeId, frames: s.frames, canvasW: Math.round(r.width), canvasH: Math.round(r.height), panelOpen: s.panelOpen }; });
    const off = await ipage.$eval('#f', (el) => { const r = el.getBoundingClientRect(); return { x: r.left, y: r.top }; });
    const listCount = await frame.$$eval('#view-list .item', (els) => els.length);
    await frame.evaluate(() => { window.__hainanMap.freeze(true); }); await sleep(300);
    await waitCond(frame, () => { const s = window.__hainanMap.state(); return s.settled === true && s.cam.settled === true; }, 25000, 150);
    const target = ctx.ids[3];
    await frame.evaluate((id) => { const m = window.__hainanMap; const p = m.pin(id); if (p) m.setCamera({ target: [p.x, p.ground + p.height * 0.6, p.z], dist: 40, theta: -0.35, phi: 0.98 }); }, target);
    await waitCond(frame, () => { const s = window.__hainanMap.state(); return s.settled === true && s.cam.settled === true; }, 25000, 150);
    let tries = 0, hit = null;
    for (let a = 0; a < 6 && !hit; a++) {
      if (a > 0) { await frame.evaluate((dt) => window.__hainanMap.setCamera({ theta: -0.35 + dt, phi: 0.98 + 0.025 }), (a % 2 ? 1 : -1) * 0.1 * a); await waitCond(frame, () => window.__hainanMap.state().settled === true, 18000, 150); await sleep(150); }
      const pin = await frame.evaluate((id) => { const p = window.__hainanMap.pin(id); return p && p.screen ? { x: p.screen.x, y: p.screen.y } : null; }, target);
      if (!pin) continue;
      tries = a + 1;
      const cx = off.x + pin.x, cy = off.y + pin.y;
      await ipage.mouse.move(cx - 2, cy - 2); await ipage.mouse.move(cx, cy); await sleep(320);
      const hov = await frame.evaluate((id) => { const m = window.__hainanMap; const s = m.state(); return { hoverId: s.hoverId, pointing: document.getElementById('gl').classList.contains('pointing') }; }, target);
      if (hov.hoverId === target && hov.pointing) {
        let clicked = null;
        for (let k = 0; k < 4 && !clicked; k++) {
          const before = await frame.evaluate(() => window.__hainanMap.state().activeId);
          await ipage.mouse.down(); await ipage.mouse.up(); await sleep(700);
          const st = await frame.evaluate(() => { const m = window.__hainanMap; const s = m.state(); const p = m.photo(); return { activeId: s.activeId, panelOpen: s.panelOpen, photoId: p.id, w: p.w, h: p.h, inline: p.inline, loaded: p.loaded }; });
          if (st.activeId === target) clicked = { try: k + 1, before, after: st };
          else await sleep(240);
        }
        if (clicked) {
          const loaded = await waitCond(frame, (id) => { const m = window.__hainanMap; const p = m.photo(); return m.state().activeId === id && p.id === id && p.loaded === true; }, 12000, 150, target);
          const fin = await frame.evaluate(() => { const m = window.__hainanMap; const s = m.state(); const p = m.photo(); return { activeId: s.activeId, panelOpen: s.panelOpen, photoId: p.id, w: p.w, h: p.h, inline: p.inline }; });
          hit = { attempt: a + 1, before: clicked.before, clickTries: clicked.try, hoverId: hov.hoverId, pointing: hov.pointing, after: fin, loaded };
        }
      } else { await ipage.mouse.move(off.x + 20, off.y + 300); await sleep(220); }
    }
    // iframe 内真实拖动（左键平移）
    const cBefore = await frame.evaluate(() => window.__hainanMap.state().cam);
    await ipage.mouse.move(off.x + 300, off.y + 420); await sleep(80); await ipage.mouse.down(); await sleep(60); await ipage.mouse.move(off.x + 355, off.y + 442, { steps: 5 }); await ipage.mouse.move(off.x + 410, off.y + 465, { steps: 5 }); await sleep(60); await ipage.mouse.up(); await sleep(200);
    await waitCond(frame, () => window.__hainanMap.state().cam.settled === true, 15000, 150);
    const cAfter = await frame.evaluate(() => window.__hainanMap.state().cam);
    const dragDelta = Math.hypot(cAfter.target[0] - cBefore.target[0], cAfter.target[2] - cBefore.target[2]);
    await shot(ipage, 'iframe.png');
    Object.assign(iframe, { stops: fInfo.stops, canvasWidth: fInfo.canvasW, canvasHeight: fInfo.canvasH, listCount, panelOpenAfterClick: hit ? hit.after.panelOpen : null, target, attempts: tries, click: hit, hoverOk: !!(hit && hit.hoverId === target), active: hit ? hit.after.activeId : null, photo: hit ? hit.after.w : 0, photoLoaded: hit ? hit.loaded : false, dragDelta, dragOk: dragDelta > 0.3, offset: off });
  }
  report.iframe = iframe;
  check('iframe.readyStopsList', iframe.ready === true && iframe.stops === 20 && iframe.listCount === 20, { ready: iframe.ready, stops: iframe.stops, list: iframe.listCount });
  check('iframe.realClickPinAndDrag', iframe.hoverOk === true && iframe.active === iframe.target && iframe.photoLoaded === true && iframe.photo >= 400 && iframe.dragOk === true, { hover: iframe.hoverOk, active: iframe.active, target: iframe.target, photo: iframe.photo, dragDelta: iframe.dragDelta });
  await ipage.close();

  // ---------------- 390px 触控
  const mpage = await browser.newPage(); attach(mpage);
  await mpage.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
  await mpage.goto(URL_MAIN, { waitUntil: 'load', timeout: 180000 });
  await mpage.waitForFunction('window.__hainanMap && window.__hainanMap.ready', { timeout: 180000 });
  await sleep(2500);
  await waitCond(mpage, () => { const s = window.__hainanMap.state(); return s.cam.settled === true && s.frames > 4; }, 30000, 200);
  const layout0 = await mpage.evaluate(() => { const m = window.__hainanMap; const s = m.state(); const de = document.documentElement; const p = document.getElementById('panel').getBoundingClientRect(); const cv = document.getElementById('gl'); const lg = document.getElementById('license-global').getBoundingClientRect(); return { innerWidth: window.innerWidth, innerHeight: window.innerHeight, docScrollWidth: de.scrollWidth, bodyScrollWidth: document.body.scrollWidth, canvasW: cv.clientWidth, canvasH: cv.clientHeight, panel: { l: Math.round(p.left), r: Math.round(p.right), t: Math.round(p.top), b: Math.round(p.bottom), w: Math.round(p.width), h: Math.round(p.height) }, panelOpen: s.panelOpen, stops: m.stops.length, hasTouch: 'ontouchstart' in window || navigator.maxTouchPoints > 0, maxTouchPoints: navigator.maxTouchPoints, licenseVisible: lg.width > 0 && lg.height > 0 && lg.left >= 0 && lg.right <= 391 }; });
  const tabBox = await mpage.$eval('#panel .tabs button[data-tab="list"]', (el) => { const r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height }; });
  await mpage.touchscreen.tap(tabBox.x, tabBox.y); await sleep(600);
  const listCount = await mpage.$$eval('#view-list .item', (els) => els.length);
  const mid = ctx.ids[8];
  await mpage.$eval('#view-list .item[data-id="' + mid + '"]', (el) => el.scrollIntoView({ block: 'center' })); await sleep(400);
  const pos = await mpage.$eval('#view-list .item[data-id="' + mid + '"]', (el) => { const r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
  await mpage.touchscreen.tap(pos.x, pos.y); await sleep(700);
  const tappedOk = await waitCond(mpage, (id) => { const m = window.__hainanMap; const s = m.state(); const p = m.photo(); return s.activeId === id && p.id === id; }, 8000, 150, mid);
  const loadedOk = await waitCond(mpage, (id) => { const p = window.__hainanMap.photo(); return p.id === id && p.loaded === true; }, 12000, 150, mid);
  const mInfo = await mpage.evaluate((id) => { const m = window.__hainanMap; const s = m.state(); const p = m.photo(); const im = document.getElementById('ph-img'); const r = im ? im.getBoundingClientRect() : null; const pn = document.getElementById('panel').getBoundingClientRect(); return { activeId: s.activeId, panelOpen: s.panelOpen, photoId: p.id, loaded: p.loaded, w: p.w, h: p.h, inline: p.inline, imgRect: r ? { l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height) } : null, docScrollWidth: document.documentElement.scrollWidth, bodyScrollWidth: document.body.scrollWidth, canvasW: document.getElementById('gl').clientWidth, panel: { l: Math.round(pn.left), r: Math.round(pn.right), w: Math.round(pn.width), h: Math.round(pn.height) }, caption: p.caption.slice(0, 150), maxTouchPoints: navigator.maxTouchPoints }; }, mid);
  await sleep(400); await shot(mpage, 'mobile.png');
  const mobile = { layout0, listCount, tapped: mid, active: mInfo.activeId, activeOk: tappedOk, photoOk: loadedOk, photoW: mInfo.w, photoH: mInfo.h, inline: mInfo.inline, imgRect: mInfo.imgRect, docScrollWidth: mInfo.docScrollWidth, bodyScrollWidth: mInfo.bodyScrollWidth, canvasW: mInfo.canvasW, panel: mInfo.panel, maxTouchPoints: mInfo.maxTouchPoints, hasTouch: layout0.hasTouch, caption: mInfo.caption };
  report.mobile = mobile;
  const noOverflow = layout0.docScrollWidth <= 390 && layout0.bodyScrollWidth <= 390 && mInfo.docScrollWidth <= 390 && mInfo.bodyScrollWidth <= 390 && layout0.canvasW === 390 && mInfo.panel.r <= 391 && mInfo.panel.l >= -1;
  const photoVisible = !!(mInfo.imgRect && mInfo.imgRect.w > 100 && mInfo.imgRect.h > 50 && mInfo.imgRect.l >= -1 && mInfo.imgRect.r <= 391 && mInfo.imgRect.t >= 0 && mInfo.imgRect.b <= 845);
  check('mobile390.realTouchNoOverflowPhoto', layout0.innerWidth === 390 && mInfo.maxTouchPoints > 0 && noOverflow && listCount === 20 && tappedOk === true && loadedOk === true && photoVisible && mInfo.inline === true && layout0.licenseVisible === true, { layout0, mInfo, listCount, tappedOk, loadedOk, photoVisible, noOverflow });
  await mpage.close();
}
