// 截取局部放大图，便于检查标签与引线细节
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const EXE = process.env.BROWSER || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const base = pathToFileURL(path.join(ROOT, 'dist', 'shandong-3d-guide.html')).href;
const OUT = path.join(ROOT, 'shots');
const query = process.argv[2] || '?q=high&stop=4';
const [cx, cy, cw, ch] = (process.argv[3] || '620,220,420,320').split(',').map(Number);
const clip = { x: cx, y: cy, width: cw, height: ch };
const file = process.argv[4] || 'crop.png';
const dpr = Number(process.argv[5] || 2);

const browser = await chromium.launch({ executablePath: EXE, headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: dpr });
await page.goto(base + query);
await page.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 120000 });
await page.waitForTimeout(3200);
await page.screenshot({ path: path.join(OUT, file), clip, timeout: 180000 });
console.log('saved', file);
await browser.close();
