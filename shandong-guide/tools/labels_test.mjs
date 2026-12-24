// 标签布局检查：多个视角下检查标签不互相重叠、被挪开的标签有引线
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const EXE = process.env.BROWSER || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const base = pathToFileURL(path.join(ROOT, 'dist', 'shandong-3d-guide.html')).href;
const OUT = path.join(ROOT, 'shots');
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ executablePath: EXE, headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
const report = [];
for (const [name, query] of [['overview', '?q=low'], ['taishan', '?q=low&stop=4'], ['qingdao', '?q=low&stop=17']]) {
  await page.goto(base + query);
  await page.waitForFunction(() => window.__guide && window.__guide.ready, null, { timeout: 120000 });
  await page.evaluate((q) => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))), query);
  await page.waitForTimeout(2500);
  await page.evaluate(() => new Promise((r) => requestAnimationFrame(r)));
  const data = await page.evaluate(() => {
    const sr = document.getElementById('stage').getBoundingClientRect();
    const pins = [...document.querySelectorAll('.pin-label')].filter((e) => e.style.opacity === '1');
    const paths = [...document.querySelectorAll('.leaders path')].filter((e) => e.style.opacity !== '0');
    return {
      labels: pins.map((e) => { const r = e.getBoundingClientRect(); return { name: e.querySelector('.pl-name').textContent, active: e.classList.contains('is-active'), x: r.left - sr.left, y: r.top - sr.top, w: r.width, h: r.height }; }),
      leaders: paths.map((e) => ({ d: e.getAttribute('d'), opacity: e.style.opacity })),
      dots: [...document.querySelectorAll('.leaders circle')].filter((e) => e.style.opacity !== '0').map((e) => ({ cx: e.getAttribute('cx'), cy: e.getAttribute('cy') })),
    };
  });
  let overlaps = [];
  for (let i = 0; i < data.labels.length; i++) for (let j = i + 1; j < data.labels.length; j++) {
    const a = data.labels[i], b = data.labels[j];
    const ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
    const oy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
    if (ox > 0.5 && oy > 0.5) overlaps.push([a.name, b.name, +ox.toFixed(1), +oy.toFixed(1)]);
  }
  const shift = (d) => {
    const m = d.match(/M([\d.]+) ([\d.]+)L([\d.]+) ([\d.]+)/);
    return m ? Math.hypot(+m[3] - +m[1], +m[4] - +m[2]) : 0;
  };
  const rec = { view: name, visible: data.labels.length, names: data.labels.map((l) => l.name + (l.active ? '*' : '')), leaders: data.leaders.length, leaderLen: data.leaders.map((l) => +shift(l.d).toFixed(0)), overlaps };
  report.push(rec);
  console.log(JSON.stringify(rec));
  await page.screenshot({ path: path.join(OUT, 'labels_' + name + '.png'), timeout: 180000 }).catch(() => {});
}
console.log('errors', JSON.stringify(errors));
fs.writeFileSync(path.join(OUT, 'labels_test.json'), JSON.stringify(report, null, 1));
await browser.close();
