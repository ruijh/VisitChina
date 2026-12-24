import puppeteer from 'puppeteer-core';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const target = 'E:/3D地图/jiangsu-guide/dist/jiangsu-3d-travel-map.html';
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, timeout: 90000, args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
const page = await browser.newPage();
const errors = [];
page.on('pageerror', e => errors.push('PAGEERROR ' + e.message));
page.on('console', m => { if (m.type() === 'error') errors.push('CONSOLE ' + m.text()); });
const reqs = [];
page.on('request', r => { if (/^https?:/i.test(r.url())) reqs.push(r.url()); });
await page.setViewport({ width: 1080, height: 760, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(target).href, { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction(() => window.__jiangsuMap?.ready === true, { timeout: 120000, polling: 200 });
await new Promise(r => setTimeout(r, 1500));
const info = await page.evaluate(() => {
  const app = window.__jiangsuMap, st = app.state();
  const photo = app.photo();
  return {
    gpu: app.gpu, quality: app.quality, state: st,
    stops: app.stops.length,
    pinsOnScreen: app.stops.map(s => { const p = app.pin(s.id); return { id: s.id, screen: p.screen, base: p.baseScreen, glow: p.glow }; }),
    photo: { w: photo.w, h: photo.h, cap: photo.caption.slice(0, 120), loaded: photo.loaded },
    banner: document.getElementById('license-banner').textContent,
    credits: document.getElementById('credits').textContent.slice(0, 200),
    listCount: document.querySelectorAll('#view-list .item').length,
    labels: app.labels().pins.length,
    places: app.labels().places.length
  };
});
await page.screenshot({ path: 'E:/3D地图/jiangsu-guide/verify/smoke.png' });
// test clicking list item 0 and a real pin
await page.click('#panel [data-tab="list"]');
await page.click('#view-list .item[data-id="qinhu"]');
await page.waitForFunction(() => window.__jiangsuMap.state().activeId === 'qinhu', { timeout: 20000 });
await page.waitForFunction(() => document.querySelector('#ph-img')?.complete && document.querySelector('#ph-img').naturalWidth >= 400, { timeout: 20000 });
const after = await page.evaluate(() => ({ active: window.__jiangsuMap.state().activeId, cap: document.querySelector('#view-detail figcaption')?.textContent?.slice(0, 160), warn: document.querySelector('#view-detail .lic-warn')?.textContent?.slice(0, 200), warnCls: !!document.querySelector('#view-detail .lic-warn'), img: [document.querySelector('#ph-img')?.naturalWidth, document.querySelector('#ph-img')?.naturalHeight] }));
await page.screenshot({ path: 'E:/3D地图/jiangsu-guide/verify/smoke_detail.png' });
console.log(JSON.stringify({ errors, reqs, info: { ...info, pinsOnScreen: info.pinsOnScreen.map(p => ({ id: p.id, screen: p.screen && [Math.round(p.screen.x), Math.round(p.screen.y)], base: p.base && [Math.round(p.base.x), Math.round(p.base.y)] })) }, after }, null, 1));
await browser.close();
