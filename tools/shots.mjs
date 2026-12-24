// 多视角快速截图：总览、收起侧栏、皖南近景、指定站点、窄屏，供迭代时肉眼核对
// 用法：node tools/shots.mjs [name ...]   （不带参数则全部）
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import puppeteer from 'puppeteer-core';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const FILE = path.join(ROOT, 'anhui-map', 'dist', 'anhui-3d-travel-map.html');
const OUT = path.join(ROOT, 'anhui-map', 'verify', 'shots');
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
await fs.mkdir(OUT, { recursive: true });

const VIEWS = {
  overview: async (page) => { await sleep(1200); },
  closed: async (page) => { await page.evaluate(() => window.__anhuiMap.setPanelOpen(false)); await sleep(1500); },
  wannan: async (page) => {
    await page.evaluate(() => {
      const M = window.__anhuiMap;
      M.setPanelOpen(false);
      const p = M.project(118.2, 30.05);
      M.setCamera({ target: { x: p.x, y: 5, z: p.z }, dist: 62, theta: -0.2, phi: 0.95 });
    });
    await sleep(1500);
  },
  north: async (page) => {
    await page.evaluate(() => {
      const M = window.__anhuiMap;
      M.setPanelOpen(false);
      const p = M.project(116.6, 32.9);
      M.setCamera({ target: { x: p.x, y: 2, z: p.z }, dist: 80, theta: 0.4, phi: 0.9 });
    });
    await sleep(1500);
  },
  huangshan: async (page) => { await page.evaluate(() => window.__anhuiMap.goto(17)); await sleep(2500); },
  chaohu: async (page) => { await page.evaluate(() => window.__anhuiMap.goto(3)); await sleep(2500); },
  bozhou: async (page) => { await page.evaluate(() => window.__anhuiMap.goto(9)); await sleep(2500); },
  list: async (page) => { await page.click('#panel .tabs button[data-tab="list"]'); await sleep(600); }
};

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: 'new',
  args: ['--no-sandbox', '--enable-webgl', '--ignore-gpu-blocklist', '--use-angle=swiftshader', '--window-size=1440,900']
});
const errors = [];
async function open(w, h) {
  const page = await browser.newPage();
  await page.setViewport({ width: w, height: h, deviceScaleFactor: 1 });
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push('PAGEERROR ' + e.message));
  await page.goto(pathToFileURL(FILE).href, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__anhuiMap && window.__anhuiMap.ready, { timeout: 40000 });
  return page;
}

const names = process.argv.slice(2);
const wide = (names.length ? names : Object.keys(VIEWS)).filter((n) => n !== 'narrow');
// 每个视角开一个新页面再关掉：同机 SwiftShader 下多页同时渲染会互相抢 CPU
let page;
for (const n of wide) {
  if (!VIEWS[n]) { console.log('未知视角', n); continue; }
  page = await open(1440, 900);
  await VIEWS[n](page);
  await page.screenshot({ path: path.join(OUT, n + '.jpg'), type: 'jpeg', quality: 82 });
  const st = await page.evaluate(() => { const s = window.__anhuiMap.state(); return { dist: +s.cam.dist.toFixed(1), frames: s.frames, W: s.W, H: s.H }; });
  console.log(n, JSON.stringify(st));
  await page.close();
}
if (!names.length || names.includes('narrow')) {
  page = await open(430, 860);
  await sleep(1200);
  await page.screenshot({ path: path.join(OUT, 'narrow.jpg'), type: 'jpeg', quality: 82 });
  await page.evaluate(() => window.__anhuiMap.setPanelOpen(false));
  await sleep(1500);
  await page.screenshot({ path: path.join(OUT, 'narrow_closed.jpg'), type: 'jpeg', quality: 82 });
  console.log('narrow ok');
}
console.log('errors', JSON.stringify(errors));
await browser.close();
