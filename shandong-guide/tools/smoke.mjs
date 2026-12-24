// 冒烟测试：打开成品 HTML，检查无报错并截图
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const EXE = process.env.BROWSER || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const url = pathToFileURL(path.join(ROOT, 'dist', 'shandong-3d-guide.html')).href + (process.argv[2] || '');
const outDir = path.join(ROOT, 'shots');
fs.mkdirSync(outDir, { recursive: true });

const browser = await chromium.launch({
  executablePath: EXE,
  headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--disable-gpu-vsync'],
});
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.type() + ': ' + m.text()); });
page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
await page.goto(url);
await page.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 60000 }).catch(() => {});
await page.waitForTimeout(2500);
const info = await page.evaluate(() => (window.__guide ? { state: window.__guide.state(), size: window.__guide.size(), cam: window.__guide.camera(), gl: (() => { const c = document.createElement('canvas'); const g = c.getContext('webgl2'); if (!g) return 'no webgl2'; const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'webgl2 ok'; })() } : null));
await page.screenshot({ path: path.join(outDir, 'smoke.png') });
console.log(JSON.stringify({ info, errors }, null, 1));
await browser.close();
