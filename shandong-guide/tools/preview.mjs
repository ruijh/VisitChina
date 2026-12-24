// 成品预览截图：全景、当前站、全部景点列表
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const EXE = process.env.BROWSER || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const base = pathToFileURL(path.join(ROOT, 'dist', 'shandong-3d-guide.html')).href;
const OUT = path.join(ROOT, 'shots');
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({
  executablePath: EXE, headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'],
});
const errors = [];
async function shot(query, file, after) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(base + query);
  await page.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 120000 });
  await page.waitForTimeout(3500);
  if (after) await after(page);
  await page.screenshot({ path: path.join(OUT, file), timeout: 180000 });
  await page.close();
  console.log('saved', file);
}

await shot('?q=high', 'preview_overview.png');
await shot('?q=high&stop=4', 'preview_taishan.png');
await shot('?q=high&stop=17', 'preview_laoshan.png', async (page) => {
  await page.click('.tab[data-tab="list"]');
  await page.waitForTimeout(800);
});
console.log('errors', JSON.stringify(errors));
await browser.close();
