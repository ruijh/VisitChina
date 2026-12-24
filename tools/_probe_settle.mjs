import path from 'node:path';
import { pathToFileURL } from 'node:url';
import puppeteer from 'puppeteer-core';
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: 'new', args: ['--no-sandbox', '--enable-webgl', '--ignore-gpu-blocklist', '--use-angle=swiftshader', '--window-size=1440,900'] });
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900 });
await page.goto(pathToFileURL(path.resolve('jiangsu-map/dist/jiangsu-3d-travel-map.html')).href, { waitUntil: 'load', timeout: 120000 });
await page.waitForFunction(() => window.__jiangsuMap && window.__jiangsuMap.ready, { timeout: 120000 });
await page.evaluate(() => {
  window.__jiangsuMap.setAnim(false);
  window.__jiangsuMap.setCamera({ target: { x: 0, y: 0.6, z: 2 }, dist: 120, theta: -0.3, phi: 0.9 });
});
for (let i = 0; i < 8; i++) {
  await new Promise((r) => setTimeout(r, 1500));
  const s = await page.evaluate(() => { const st = window.__jiangsuMap.state(); return { settled: st.settled, cam: st.cam, vo: st.viewOffset, frames: st.frames }; });
  console.log(i, JSON.stringify(s));
  if (s.settled) break;
}
await browser.close();
