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
// Check the actual projected DOM after resize, including the guide shell's header.
async function checkMapLayout(page, frame, width, height) {
  await page.setViewportSize({width,height});
  await frame.evaluate(async () => {
    await document.fonts.ready;
    for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
  });
  assert.ok(await page.evaluate(fits) && await frame.evaluate(fits), 'Map overflow at '+width);
  const conflicts = await frame.evaluate(() => {
    const selectors = [
      '#labels .plabel','#labels .pin-label','#labels .place','#labels .place-label',
      '#labels .dlabel','#labels .lbl','#names .pin-label','.map-station-button','.map-tag',
      '#atlas-theme-open','#brand h1','#tools > button','#tools .chips',
      '.zoom button','#tourbar button','#station-list-toggle','.side .help','.credit','#stateText'
    ];
    const landscape = innerWidth > innerHeight && innerHeight <= 505;
    if (landscape) selectors.push('#map-options',
      '.map-control button','.map-tools button','.mode-switch button','.tour button',
      '#close-detail','#close-list','#sb-toggle','#panel-toggle','#btn-close','#layers button'
    );
    const seen = [], errors = [];
    for (const el of document.querySelectorAll(selectors.join(','))) {
      const box = el.getBoundingClientRect();
      if (!box.width || !box.height || box.right <= 0 || box.left >= innerWidth ||
          box.bottom <= 0 || box.top >= innerHeight || el.closest('[hidden]')) continue;
      if (!el.checkVisibility({opacityProperty:true,visibilityProperty:true})) continue;
      const name = el.id || el.textContent.trim().slice(0,24);
      if (landscape && el.matches('button:not(:disabled)') && !el.closest('[inert]') &&
          getComputedStyle(el).pointerEvents !== 'none') {
        const target = document.elementFromPoint(box.x+box.width/2,box.y+box.height/2);
        if (!target || !el.contains(target)) errors.push([name,'blocked by '+(target?.id || target?.localName)]);
      }
      for (const other of seen) {
        if (other.el.contains(el)) continue;
        if (Math.min(box.right,other.box.right) - Math.max(box.left,other.box.left) > 1 &&
            Math.min(box.bottom,other.box.bottom) - Math.max(box.top,other.box.top) > 1) {
          errors.push([other.name,name]);
        }
      }
      seen.push({el,box,name});
    }
    return errors;
  });
  assert.deepEqual(conflicts, [], 'Map collision at '+width+'px '+JSON.stringify(conflicts.slice(0,4)));
}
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
  for (const [width,height] of [
    [1440,900],[1111,900],[1110,900],[1024,900],[861,900],[860,900],[821,900],[820,900],
    [741,900],[740,900],[601,900],[600,900],[390,844],[375,812],[360,740],[320,640],
    [568,320],[667,375],[844,390],[932,430]
  ]) {
    await page.setViewportSize({width,height});
    const issues = await page.evaluate(() => {
      const problems = [];
      const box = el => el.getBoundingClientRect();
      const range = new Range();
      const singleLine = (node,stop) => {
        range.selectNodeContents(node);
        if (stop) range.setEndBefore(stop);
        const rects = [...range.getClientRects()].filter(r => r.width && r.height);
        // Text with mixed sizes can have multiple rectangles on the same baseline.
        if (rects.length && Math.min(...rects.map(r=>r.bottom)) <= Math.max(...rects.map(r=>r.top))) {
          problems.push('wrapped '+node.textContent);
        }
      };
      singleLine(document.querySelector('.wordmark'),document.querySelector('.wordmark small'));
      for (const el of document.querySelectorAll([
        '.wordmark small','.topline nav a','.hero h1','.hero-intro span','.hero-note','.start',
        '.feature-mark span','.feature h2','.feature p','.section-kicker','.index-head h2','.index-head p',
        '.atlas-intro h3','.atlas-intro p','.sights span','.info h2','.province-foot span','footer > *'
      ].join(','))) {
        singleLine(el);
        if (el.clientWidth && el.scrollWidth > el.clientWidth+1) problems.push('overflow '+el.textContent);
      }
      const photo = box(document.querySelector('.hero-picture'));
      const caption = box(document.querySelector('.hero-picture figcaption'));
      if (caption.top < photo.top - 1 || caption.bottom > photo.bottom + 1 ||
          caption.left < photo.left - 1 || caption.right > photo.right + 1) problems.push('cover credit');
      for (const mark of document.querySelectorAll('.feature-mark')) {
        const frame = box(mark), content = box(mark.firstElementChild);
        const copy = box(mark.nextElementSibling);
        const gap = Math.max(copy.left-frame.right,copy.top-frame.bottom);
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
      await checkMapLayout(guide,frame,1366,820);
      await screenshot(guide,r.id);
      await checkMapLayout(guide,frame,320,640);
      await checkMapLayout(guide,frame,568,320);
      const options = frame.locator('#map-options');
      if (await options.isVisible()) {
        await options.click();
        await checkMapLayout(guide,frame,568,320);
        await options.click();
      }
      await checkMapLayout(guide,frame,667,375);
      await checkMapLayout(guide,frame,844,390);
      await checkMapLayout(guide,frame,932,430);
      await checkMapLayout(guide,frame,390,844);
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
