// 调试：帧率测量与冻结帧差异定位
import { chromium } from 'playwright-core';
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const EXE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const base = pathToFileURL(path.join(ROOT, 'dist', 'shandong-3d-guide.html')).href;
const browser = await chromium.launch({ executablePath: EXE, headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
await page.goto(base + '?q=low&stop=4');
await page.waitForFunction(() => window.__guide && window.__guide.ready);
await page.waitForTimeout(1500);
const measure = (label) => page.evaluate((lb) => new Promise((res) => { const f0 = window.__guide.state().frames; const t0 = performance.now(); setTimeout(() => { const f1 = window.__guide.state().frames; res(lb + ': ' + ((performance.now() - t0) / Math.max(1, f1 - f0)).toFixed(1) + ' ms/frame, size ' + JSON.stringify(window.__guide.size())); }, 3000); }), label);
console.log(await measure('focus low'));
await page.evaluate(() => { window.__guide.setSidebar(false); });
await page.waitForTimeout(3000);
console.log(await measure('collapsed low'));
await page.evaluate(() => window.__guide.overview());
await page.waitForTimeout(3000);
console.log(await measure('overview low'));
// 冻结差异
await page.evaluate(() => window.__guide.freeze(true));
await page.waitForTimeout(1500);
const clip = await page.evaluate(() => { const r = document.getElementById('stage').getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), width: Math.round(r.width), height: Math.round(r.height) }; });
const a = await page.screenshot({ clip }); await page.waitForTimeout(800); const b = await page.screenshot({ clip });
fs.writeFileSync(path.join(ROOT, 'shots', 'dbg_a.png'), a); fs.writeFileSync(path.join(ROOT, 'shots', 'dbg_b.png'), b);
console.log('frozen identical:', Buffer.compare(a, b) === 0);
await browser.close();
