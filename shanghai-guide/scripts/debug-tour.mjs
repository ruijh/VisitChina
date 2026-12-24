// 定位导览推进与侧栏收起画布的时序问题
import { chromium } from 'playwright';
import path from 'node:path';
process.chdir(path.resolve(import.meta.dirname, '..'));
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
page.on('console', (m) => { if (m.type() === 'error') console.log('console', m.text()); });
page.on('pageerror', (e) => console.log('error', e.message));
await page.goto('file:///' + path.resolve('dist/shanghai-3d-guide.html').replace(/\\/g, '/'));
await page.waitForFunction(() => window.__guide && document.querySelector('#loading.done'), null, { timeout: 90000 });
await page.evaluate(() => {
  window._frameCount = 0; window._frameTimes = [];
  const map = window.__guide.map; const u = map.update.bind(map);
  map.update = (dt, time) => { window._frameCount++; if (window._frameCount % 30 === 0) window._frameTimes.push({ dt, time, now: performance.now() }); u(dt, time); };
});
await page.evaluate(() => { const g = window.__guide; g.goto(0); g.play(); });
for (let k = 0; k < 12; k++) {
  await page.waitForTimeout(3000);
  const x = await page.evaluate(() => { const g = window.__guide, i = g.info(); return { now: performance.now(), i: i.i, phase: g.tour.phase, t0: g.tour.t0, playing: g.tour.playing, flight: i.flight, frames: window._frameCount, ft: window._frameTimes.slice(-1)[0], dist: i.camera.dist, autoRotate: g.map.controls.autoRotate, fill: document.querySelector('#tour-fill').style.transform }; });
  console.log('tour', JSON.stringify(x));
  if (x.i >= 2) break;
}
await page.evaluate(() => { const g = window.__guide; g.pause(); g.setSidebar(true); });
await page.waitForTimeout(2200);
await page.evaluate(() => { window._sidebarEvents = []; const sb = document.querySelector('#sidebar'); sb.addEventListener('transitionend', (e) => window._sidebarEvents.push({ property: e.propertyName, target: sb.getBoundingClientRect().width, now: performance.now() })); });
await page.evaluate(() => window.__guide.setSidebar(false));
for (let k = 0; k < 8; k++) {
  await page.waitForTimeout(700);
  const x = await page.evaluate(() => ({ c: document.querySelector('#gl').getBoundingClientRect().width, wrap: document.querySelector('#map-wrap').getBoundingClientRect().width, app: document.querySelector('#app').className, sb: document.querySelector('#sidebar').getBoundingClientRect().width, css: getComputedStyle(document.querySelector('#sidebar')).width, events: window._sidebarEvents }));
  console.log('sidebar', JSON.stringify(x));
}
await browser.close();