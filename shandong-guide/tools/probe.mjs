// 打印指定视角下的图钉与标签状态，用于调试标签避让
import { chromium } from 'playwright-core';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const EXE = process.env.BROWSER || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const base = pathToFileURL(path.join(ROOT, 'dist', 'shandong-3d-guide.html')).href;
const query = process.argv[2] || '?q=low&stop=17';
const browser = await chromium.launch({ executablePath: EXE, headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
await page.goto(base + query);
await page.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 120000 });
await page.waitForTimeout(2500);
const info = await page.evaluate(() => {
  const g = window.__guide;
  return {
    cam: g.camera(),
    pins: g.pins().map((p) => ({ id: p.id, shown: p.labelShown, act: p.act, hx: p.headScreen.x, hy: p.headScreen.y, ok: p.headScreen.ok, inView: p.inView })),
  };
});
console.log('cam', JSON.stringify(info.cam));
for (const p of info.pins) if (p.ok && p.hx > -40 && p.hx < 1480 && p.hy > -40 && p.hy < 940) console.log(JSON.stringify(p));
await browser.close();
