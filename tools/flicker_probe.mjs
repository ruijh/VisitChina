// 闪烁探针：关闭动画后连续截图，保存 PNG 供像素级比对
import path from 'node:path';
import fs from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import puppeteer from 'puppeteer-core';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const FILE = path.join(ROOT, 'anhui-map', 'dist', 'anhui-3d-travel-map.html');
const OUT = path.join(ROOT, 'anhui-map', 'verify');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const browser = await puppeteer.launch({
  executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  headless: 'new',
  args: ['--no-sandbox', '--enable-webgl', '--ignore-gpu-blocklist', '--use-angle=swiftshader']
});
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(FILE).href, { waitUntil: 'load' });
await page.waitForFunction(() => window.__anhuiMap && window.__anhuiMap.ready, { timeout: 40000 });
await sleep(1000);
await page.evaluate(() => {
  window.__anhuiMap.setAnim(false);
  window.__anhuiMap.setCamera({ target: { x: 0, y: 0.6, z: 2 }, dist: 120, theta: -0.3, phi: 0.9 });
});
await sleep(2000);
const states = [];
for (let k = 0; k < 4; k++) {
  const st = await page.evaluate(() => window.__anhuiMap.state());
  states.push({ frames: st.frames, dist: st.cam.dist, theta: st.cam.theta, vo: st.viewOffset });
  await page.screenshot({ path: path.join(OUT, `probe_${k}.png`) });
  await sleep(300);
}
console.log(JSON.stringify(states));
await browser.close();
