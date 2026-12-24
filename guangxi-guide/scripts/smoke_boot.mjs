// 最小启动冒烟检查（非完整验收）：确认单文件 HTML 在真实 Chrome 中可启动、暴露 __guangxiMap、无 JS 报错/外网请求
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import puppeteer from 'puppeteer-core';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const url = pathToFileURL(path.join(ROOT, 'dist', 'guangxi-3d-travel-map.html')).href;
const external = [];
const jsErrors = [];
const consoleErrors = [];

const browser = await puppeteer.launch({
  executablePath: CHROME, headless: true, timeout: 90000,
  args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'],
  defaultViewport: { width: 1440, height: 900 }
});
try {
  const page = await browser.newPage();
  page.on('request', (r) => { if (/^https?:/i.test(r.url())) external.push(r.url()); });
  page.on('pageerror', (e) => jsErrors.push(String(e && e.message || e)));
  page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await page.waitForFunction('window.__guangxiMap && window.__guangxiMap.ready', { timeout: 90000, polling: 200 });
  await page.waitForFunction('window.__guangxiMap.state().frames > 5', { timeout: 60000, polling: 200 });
  const info = await page.evaluate(() => {
    const m = window.__guangxiMap;
    const st = m.state();
    return {
      title: document.title,
      brand: (document.querySelector('#brand h1') || {}).textContent,
      scripts: document.querySelectorAll('script[src], link[rel="stylesheet"][href]').length,
      stops: m.stops.length,
      firstStop: m.stops[0],
      items: document.querySelectorAll('#view-list .item').length,
      api: ['stops', 'state', 'pin', 'labels', 'pickAt', 'freeze', 'setCamera', 'reset', 'setPanelOpen', 'photo'].filter((k) => typeof m[k] === 'function' || k === 'stops'),
      gpu: m.gpu, quality: m.quality, frames: st.frames, W: st.W, H: st.H, dpr: st.dpr,
      camSettled: st.cam.settled, camDist: st.cam.dist,
      photo: m.photo(),
      licenseWarnInDom: document.body.innerText.includes('未确认开放许可'),
      creditsHasWarning: (document.querySelector('#credits') || {}).textContent?.includes('许可未确认'),
      beihai: (() => {
        m.select('beihai_silver');
        const w = document.querySelector('#view-detail .license-warn');
        const cap = document.querySelector('#view-detail figcaption');
        return {
          warn: w ? w.textContent : '',
          hasWarning: !!w && w.textContent.includes('未确认开放许可') && w.textContent.includes('公开再利用须获得权利人许可'),
          listBadge: (document.querySelector('#view-list .lic-warn') || {}).textContent || '',
          captionLen: cap ? cap.textContent.length : 0,
          activeId: m.state().activeId
        };
      })()
    };
  });
  console.log(JSON.stringify({ ok: jsErrors.length === 0 && external.length === 0, jsErrors, consoleErrors, external, info }, null, 2));
  if (jsErrors.length || external.length) process.exit(1);
} finally {
  await browser.close();
}
