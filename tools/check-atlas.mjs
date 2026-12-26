import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { regions } from './guides.mjs';

const base = process.env.VISIT_BASE || 'http://127.0.0.1:8088/VisitChina/';
const browser = await chromium.launch({headless:true, executablePath:process.env.CHROME_PATH,
  args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const errors = [];
const expected = new Map(regions.map(r => [r.id, r.name]));
try {
  const page = await browser.newPage({viewport:{width:1440,height:1000},hasTouch:true});
  page.on('pageerror', e => errors.push(e.message));
  page.on('response', res => { if (res.status() >= 400) errors.push(res.url()); });
  await page.goto(base + '#atlas');
  const atlas = page.locator('#atlas'), svg = page.locator('.china-map');
  const area = id => svg.locator('[data-guide="' + id + '"]');
  assert.equal(await svg.locator('a.atlas-region').count(), 34);
  assert.equal(await svg.locator('.land').count(), 34);

  // Capture real pointer events before following the links. Afterwards we also
  // navigate through an outline, a small-region label, and a keyboard link.
  await page.evaluate(() => {
    window.visits = [];
    document.addEventListener('click', event => {
      const link = event.target.closest('a.atlas-region');
      if (link && !event.defaultPrevented && window.visits) {
        window.visits.push(link.getAttribute('href'));
        event.preventDefault();
      }
    });
  });
  for (const width of [1440,1024,820,390,320]) {
    await page.setViewportSize({width,height:1000});
    await atlas.evaluate(el => el.scrollIntoView());
    const labels = await svg.evaluate(el => [...el.querySelectorAll('a')].map(a => {
      const label = a.querySelector('.map-label');
      const b = label.querySelector('text').getBoundingClientRect();
      const center = label.transform.baseVal.getItem(0).matrix;
      const pin = a.querySelector('circle');
      const point = pin ? new DOMPoint(pin.cx.baseVal.value,pin.cy.baseVal.value) : new DOMPoint(center.e,center.f);
      const inside = a.querySelector('.land').isPointInFill(point);
      const unclipped = [.1,.5,.9].every(x => [.2,.5,.8].every(y =>
        document.elementFromPoint(b.left + b.width*x,b.top + b.height*y)?.closest('a') === a));
      return {id:a.dataset.guide, text:label.textContent.trim(), b:b.toJSON(), inside, unclipped};
    }));
    assert.equal(new Set(labels.map(l=>l.id)).size,34);
    for (const { id,text,b,inside,unclipped } of labels) {
      assert.equal(text,expected.get(id));
      assert.ok(inside && unclipped, width+'px: obscured or misplaced label '+id);
      for (const other of labels.filter(l=>l.id !== id)) {
        assert.ok(b.right <= other.b.left || b.left >= other.b.right ||
          b.bottom <= other.b.top || b.top >= other.b.bottom, 'Overlapping labels: '+id+' / '+other.id);
      }
      if (width === 390) {
        await page.touchscreen.tap(b.x+b.width/2,b.y+b.height/2);
        assert.equal(await page.evaluate(()=>window.visits.pop()),'guide/'+id+'/');
      }
    }
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth + 1));
    console.log(width+'px: 34 distinct region labels and position checks passed');
  }
  // In landscape the map is taller than the screen. Scroll the target into
  // view before tapping it so off-screen names aren't mistaken for occlusions.
  for (const [width,height] of [[568,320],[667,375],[844,390],[932,430]]) {
    await page.setViewportSize({width,height});
    const clear = await atlas.evaluate(el => {
      const map = el.querySelector('.atlas-viewport').getBoundingClientRect();
      return [...el.querySelectorAll('.atlas-tools button,.atlas-key')].every(control => {
        const box = control.getBoundingClientRect();
        return box.right <= map.left || box.bottom <= map.top || box.top >= map.bottom;
      });
    });
    assert.ok(clear, 'Map controls cover the overview at '+width);
    for (const id of expected.keys()) {
      const name = area(id).locator('.map-label text');
      await name.evaluate(el => el.scrollIntoView({block:'center',behavior:'instant'}));
      const box = await name.boundingBox();
      await page.touchscreen.tap(box.x+box.width/2,box.y+box.height/2);
      assert.equal(await page.evaluate(()=>window.visits.pop()),'guide/'+id+'/');
    }
    console.log(width+'px landscape: all 34 map labels accept taps');
  }
  await page.setViewportSize({width:390,height:844});
  await page.locator('.filter[data-region="东北"]').click();
  assert.equal(await svg.locator('.atlas-region:not(.muted)').count(),3);
  await page.locator('.filter[data-region="全部"]').click();
  await atlas.evaluate(el => el.scrollIntoView());
  const initial = await svg.getAttribute('viewBox');
  await atlas.locator('[data-zoom=in]').click();
  const enlarged = await svg.getAttribute('viewBox');
  assert.notEqual(enlarged, initial);
  const box = await svg.boundingBox();
  await page.mouse.move(box.x+box.width/2,box.y+box.height/2);
  await page.mouse.down();
  await page.mouse.move(box.x+box.width*.7,box.y+box.height*.65,{steps:8});
  await page.mouse.up();
  assert.notEqual(await svg.getAttribute('viewBox'),enlarged);
  assert.deepEqual(await page.evaluate(()=>window.visits),[]);
  await atlas.locator('[data-zoom=reset]').click();
  assert.equal(await svg.getAttribute('viewBox'),initial);

  await page.evaluate(()=>{window.visits=null;});
  for (const [id,method] of [['macau-guide','tap'],['xinjiang-guide','outline'],['anhui-guide','keyboard']]) {
    await atlas.evaluate(el => el.scrollIntoView());
    if (method === 'tap') await area(id).locator('text').tap();
    if (method === 'keyboard') await area(id).press('Enter');
    if (method === 'outline') {
      const point = await area(id).locator('.land').evaluate(path => {
        const box = path.getBoundingClientRect();
        for (let x=box.x+5;x<box.right;x+=5) for (let y=box.y+5;y<box.bottom;y+=5) {
          if ([0,2,-2].every(dx=>[0,2,-2].every(dy=>document.elementFromPoint(x+dx,y+dy)===path))) return {x,y};
        }
      });
      assert.ok(point);
      await page.mouse.click(point.x,point.y);
    }
    await page.waitForURL(base+'guide/'+id+'/',{timeout:90000});
    await page.frameLocator('iframe').locator('canvas').first().waitFor({state:'visible'});
    assert.equal(await page.locator('nav select').inputValue(),id);
    console.log(method,id,'3D guide opened');
    await page.goto(base+'#atlas');
  }
  assert.deepEqual(errors,[]);
} finally {
  await browser.close();
}
