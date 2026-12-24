// 冒烟测试：加载页面、截图、检查控制台错误
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import puppeteer from 'puppeteer-core';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const FILE = path.join(ROOT, 'zhejiang-map', 'dist', 'zhejiang-3d-travel-map.html');
const OUT = path.join(ROOT, 'zhejiang-map', 'verify');
const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: 'new',
  args: ['--no-sandbox', '--enable-webgl', '--ignore-gpu-blocklist', '--use-angle=swiftshader', '--window-size=1440,900']
});
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
page.on('pageerror', (e) => errors.push('PAGEERROR ' + e.message));

await page.goto(pathToFileURL(FILE).href, { waitUntil: 'load' });
await page.waitForFunction(() => window.__zhejiangMap && window.__zhejiangMap.ready, { timeout: 30000 });
await new Promise((r) => setTimeout(r, 1500));

const state = await page.evaluate(() => window.__zhejiangMap.state());
const stops = await page.evaluate(() => window.__zhejiangMap.stops.length);
await page.screenshot({ path: path.join(OUT, 'smoke.png') });
console.log(JSON.stringify({ state, stops, errors }, null, 2));
await browser.close();
