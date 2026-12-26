import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import { chromium } from 'playwright';
import { regions } from './guides.mjs';

const base = process.env.VISIT_BASE || 'http://127.0.0.1:8088/VisitChina/';
const selected = process.env.GUIDES?.split(',');
const targets = regions.filter(r => !selected || selected.includes(r.id));
assert.equal(targets.length, selected ? new Set(selected).size : 34);
const screenshotDir = process.env.VISIT_SCREENSHOT_DIR;
if (screenshotDir) await fs.mkdir(screenshotDir, {recursive:true});
const screenshot = (page, name) => screenshotDir && page.screenshot({path:path.join(screenshotDir,name+'.png')});
const browser = await chromium.launch({
  headless: true, executablePath: process.env.CHROME_PATH,
  args:['--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader']
});
const results = { home: {}, guides: {} };
const stations = 'button.item,.stop-card,.station-item,.st-item,button.card,#station-list li button';
const heading = '#view-detail h2,#detail h2,#detail-title,#plaqueTitle,#details h2,.right-panel h2,.detail h2,#tab-detail h2,#detail-view h2';
async function open(url, report) {
  const page = await browser.newPage({viewport:{width:1366,height:820}});
  report.errors = [];
  const error = message => report.errors.push(message.slice(0,240));
  page.on('pageerror', e => error(e.message));
  page.on('console', m => { if (m.type() === 'error') error(m.text()); });
  page.on('response', r => { if (r.status() >= 400) error(r.status()+' '+r.url()); });
  page.on('requestfailed', r => error(r.failure().errorText+' '+r.url()));
  page.setDefaultTimeout(15000);
  await page.goto(url, {waitUntil:'load', timeout:120000});
  return page;
}
const fits = () => document.documentElement.scrollWidth <= innerWidth + 1;
try {
  const page = await open(base, results.home);
  const count = () => page.locator('.province:not([hidden])').count();
  assert.equal(await count(), 34);
  assert.equal(await page.locator('.is-published').count(), 34);
  const search = page.locator('#province-search');
  await search.fill('四川');
  assert.equal(await count(), 1);
  await page.locator('[data-region="东北"].filter').click();
  assert.equal(await count(), 0);
  await search.fill('');
  assert.equal(await count(), 3);
  await page.locator('[data-region="华北"].filter').click();
  assert.equal(await count(), 5);
  await page.locator('[data-region="全部"].filter').click();
  assert.equal(await count(), 34);
  await page.evaluate(() => Promise.all([...document.images].map(img => {img.loading='eager';return img.decode();})));
  for (const width of [1440,1024,821,820,741,740,601,600,390,320]) {
    await page.setViewportSize({width, height:900});
    const issues = await page.evaluate(() => {
      const problems = [];
      const box = el => el.getBoundingClientRect();
      const photo = box(document.querySelector('.hero-picture'));
      const caption = box(document.querySelector('.hero-picture figcaption'));
      if (caption.top < photo.top - 1 || caption.bottom > photo.bottom + 1 ||
          caption.left < photo.left - 1 || caption.right > photo.right + 1) problems.push('cover credit');
      for (const mark of document.querySelectorAll('.feature-mark')) {
        const frame = box(mark), content = box(mark.firstElementChild);
        const gap = box(mark.nextElementSibling).left - frame.right;
        // Check the corners of the text or symbol against the circular border.
        const dx = Math.max(content.right - frame.left, frame.right - content.left) - frame.width / 2;
        const dy = Math.max(content.bottom - frame.top, frame.bottom - content.top) - frame.height / 2;
        if (gap < 8 || Math.hypot(dx,dy) >= frame.width / 2 - 1) problems.push(mark.parentElement.innerText);
      }
      for (const card of document.querySelectorAll('.province')) {
        const name = card.querySelector('h3'), intro = card.querySelector('p');
        if (box(name).height > parseFloat(getComputedStyle(name).lineHeight) + 1 ||
            intro.scrollHeight > intro.clientHeight + 1) problems.push(card.id);
      }
      return problems;
    });
    assert.deepEqual(issues, [], 'Homepage collision at '+width+'px: '+issues.join(', '));
    await page.locator('#destinations').scrollIntoViewIfNeeded();
    await screenshot(page, 'home-'+width);
    assert.ok(await page.evaluate(fits), 'Homepage overflow: '+width);
  }
  await page.close();
  for (const r of targets) {
    const report = results.guides[r.id] = {};
    let guide;
    try {
      guide = await open(base+'guide/'+r.id+'/', report);
      assert.equal(await guide.locator('meta[name="visit-china-id"]').getAttribute('content'),r.id);
      assert.equal(await guide.locator('.visit-china-homebar select').inputValue(),r.id);
      assert.equal(await guide.locator('.visit-china-homebar option').count(),34);
      const frame = guide.frames().find(f => f.url().endsWith('/map.html'));
      assert.ok(frame, 'Map frame missing');
      await frame.waitForFunction(sel => document.querySelector('canvas') && document.querySelectorAll(sel).length >= 19, stations);
      await frame.waitForFunction(() => [...document.querySelectorAll('#loading,.loading')].every(n => {
        const style = getComputedStyle(n);
        return !n.getBoundingClientRect().width || style.visibility === 'hidden' || +style.opacity === 0;
      }));
      report.state = await frame.evaluate(({stations,heading}) => {
        const stops = document.querySelectorAll(stations);
        const current = () => document.querySelector(heading)?.textContent.trim();
        const before = current();
        stops[1].click();
        const after = current();
        const canvas = [...document.querySelectorAll('canvas')].some(c => c.width && c.height && c.getBoundingClientRect().width > 0);
        const loading = [...document.querySelectorAll('#loading,.loading')].some(n => {
          const s=getComputedStyle(n);
          return n.getBoundingClientRect().width && s.visibility!=='hidden' && +s.opacity>0;
        });
        return {before,after,count:stops.length,canvas,loading};
      },{stations,heading});
      const state = report.state;
      assert.equal(state.count,r.stations);
      assert.ok(state.canvas && !state.loading, 'Map not ready');
      assert.ok(state.after && state.after !== state.before, 'Station did not change');
      await screenshot(guide,r.id);
      await guide.setViewportSize({width:390,height:844});
      await guide.waitForTimeout(250);
      assert.ok(await guide.evaluate(fits) && await frame.evaluate(fits), 'Mobile overflow');
      assert.ok(await guide.locator('nav a').first().isVisible());
      assert.equal(await guide.locator('nav a').first().evaluate(a=>a.href),base);
      await frame.locator('#atlas-theme-open').click();
      await frame.locator('#atlas-theme-menu [data-skin=night]').click();
      await frame.locator('html[data-map-ui=night]').waitFor({state:'attached'});
      if (r === targets[0]) {
        await guide.locator('nav a').first().click();
        await guide.waitForURL(base);
      }
    } catch(e) {
      report.failure = e.message.slice(0,380);
    } finally {
      if (guide) await guide.close();
    }
    console.log(r.id, JSON.stringify(report));
  }
} finally {
  await browser.close();
  if (process.env.VISIT_REPORT) await fs.writeFile(process.env.VISIT_REPORT,JSON.stringify(results,null,2));
}
const failures = Object.entries(results.guides).filter(([,r])=>r.failure || r.errors.length);
console.log(JSON.stringify({home:results.home, guides:targets.length, failures:failures.map(([id])=>id)}));
if (failures.length || results.home.errors.length) process.exitCode=1;
