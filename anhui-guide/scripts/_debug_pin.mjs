import puppeteer from 'puppeteer-core';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const target = path.join(root, 'dist', 'anhui-3d-travel-map.html');
const url = pathToFileURL(target).href;
const key = '__anhuiMap';
const wait = (page, fn, arg = null, timeout = 30000) => page.waitForFunction(fn, { timeout, polling: 200 }, arg);
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
  await page.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);
  page.on('pageerror', (e) => console.log('PAGEERR', e.message));
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await wait(page, (k) => window[k] && window[k].ready === true, key, 120000);
  await wait(page, (k) => window[k].state().settled === true, key, 30000);
  await page.click('#btn-close');
  await wait(page, (k) => window[k].state().panelOpen === false && window[k].state().settled === true, key, 30000);
  await pause(400);
  const grab = () => page.evaluate((k) => {
    const app = window[k]; const canvas = document.getElementById('gl'); const out = [];
    for (const s of app.stops) {
      const p = app.pin(s.id); if (!p.screen || !p.baseScreen) continue;
      const x = p.screen.x; const yMid = (p.screen.y + p.baseScreen.y) / 2;
      const ok = x > 24 && x < innerWidth - 24 && yMid > 24 && yMid < innerHeight - 96 && document.elementFromPoint(x, yMid) === canvas && document.elementFromPoint(x, p.baseScreen.y) === canvas;
      if (ok) out.push({ id: s.id, x, y: yMid, yBase: p.baseScreen.y, yHead: p.screen.y });
    }
    return out;
  }, key);
  const cands = await grab();
  console.log('cands', cands.length, JSON.stringify(cands.map((c) => [c.id, Math.round(c.x), Math.round(c.y)])));
  const A = cands[0];
  console.log('active before', await page.evaluate((k) => window[k].state().activeId, key));
  await page.mouse.move(A.x, A.y); await pause(300); await page.mouse.move(A.x, A.y); await pause(300);
  console.log('hoverA', JSON.stringify(await page.evaluate((k) => ({ h: window[k].state().hoverId, p: document.getElementById('gl').classList.contains('pointing') }), key)));
  await page.mouse.click(A.x, A.y);
  const okA = await wait(page, ({ k, id }) => window[k].state().activeId === id, { k: key, id: A.id }, 6000).then(() => true).catch(() => false);
  await pause(1500);
  const stA = await page.evaluate((k) => ({ active: window[k].state().activeId, settled: window[k].state().settled, cam: window[k].state().cam }), key);
  console.log('clickA', A.id, 'ok', okA, JSON.stringify(stA));
  await page.click('#btn-reset');
  await pause(200);
  const s1 = await page.evaluate((k) => window[k].state().settled, key);
  await wait(page, (k) => window[k].state().settled === true, key, 20000).catch(() => {});
  await pause(500);
  console.log('afterReset settled', s1, await page.evaluate((k) => ({ settled: window[k].state().settled, active: window[k].state().activeId }), key));
  const cands2 = await grab();
  console.log('cands2', cands2.length, JSON.stringify(cands2.map((c) => [c.id, Math.round(c.x), Math.round(c.y)])));
  for (const B of cands2) {
    if (B.id === A.id || Math.hypot(B.x - A.x, B.y - A.y) < 90) continue;
    await page.mouse.move(B.x - 3, B.y - 2); await pause(150); await page.mouse.move(B.x, B.y); await pause(700);
    const hv = await page.evaluate((k) => ({ h: window[k].state().hoverId, p: document.getElementById('gl').classList.contains('pointing') }), key);
    console.log('hoverB', B.id, JSON.stringify(hv));
    if (hv.h !== B.id) continue;
    const before = await page.evaluate((k) => window[k].state().activeId, key);
    await page.mouse.click(B.x, B.y);
    const okB = await wait(page, ({ k, id }) => window[k].state().activeId === id, { k: key, id: B.id }, 8000).then(() => true).catch(() => false);
    const after = await page.evaluate((k) => window[k].state().activeId, key);
    console.log('clickB', B.id, 'before', before, 'after', after, 'ok', okB);
    break;
  }
} catch (e) { console.log('ERR', e.message); } finally { await browser.close(); }
