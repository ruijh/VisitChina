import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const base=process.env.VISIT_BASE||'http://127.0.0.1:8088/VisitChina/';
const manifest=JSON.parse(await fs.readFile(path.join(root,'public/deployment-manifest.json'),'utf8'));
const published = process.env.GUIDES ? manifest.published.filter(id => process.env.GUIDES.split(',').includes(id)) : manifest.published;
const screenshotDir = process.env.VISIT_SCREENSHOT_DIR;
if (screenshotDir) await fs.mkdir(path.resolve(screenshotDir), {recursive:true});
const screenshot = async (page, name) => { if (screenshotDir) await page.screenshot({path:path.join(path.resolve(screenshotDir),name+'.png')}); };
const browser=await chromium.launch({headless:true,args:['--disable-dev-shm-usage']});
const context=await browser.newContext({viewport:{width:1440,height:1000},deviceScaleFactor:1});
const page=await context.newPage(); const errors=[], badRequests=[];
page.on('pageerror',e=>errors.push(e.message));
page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
page.on('response',r=>{if(r.status()>=400)badRequests.push({status:r.status(),url:r.url()});});
await page.goto(base,{waitUntil:'networkidle',timeout:60000});
const assert=(value,msg)=>{if(!value)throw Error(msg)};
assert(await page.locator('.province').count()===25,'Expected 25 destinations');
assert(await page.locator('.is-published').count()===16,'Expected 16 guide links');
const search=page.locator('#province-search');
await search.fill('四川'); assert(await page.locator('.province:not([hidden])').count()===1,'Search');
await page.locator('.filter[data-region="华北"]').click();
assert(await page.locator('.province:not([hidden])').count()===0,'Combined search filter');
await search.fill(''); await page.locator('.filter[data-region="全部"]').click(); await page.locator('.filter[data-region="华北"]').click(); assert(await page.locator('.province:not([hidden])').count()===5,'Region filter');
await page.locator('.filter[data-region="全部"]').click();
assert(await page.locator('.province:not([hidden])').count()===25,'Reset filter');
const results={home:{errors,failedRequests:badRequests},guides:{}};
await screenshot(page,'home-desktop');
await page.setViewportSize({width:390,height:844});
await screenshot(page,'home-mobile');
await page.close();
for(const id of published){
 const started=Date.now(), errors=[], failedRequests=[];
 const guide=await context.newPage();
 guide.on('pageerror',e=>errors.push(e.message));
 guide.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 guide.on('response',r=>{if(r.status()>=400)failedRequests.push({status:r.status(),url:r.url()});});
 guide.setDefaultTimeout(10000);
 try{
  await guide.goto(base+'guide/'+id+'/',{waitUntil:'load',timeout:60000});
  const load=guide.locator('#loading,.loading').first();
  if(await load.count())await load.waitFor({state:'hidden',timeout:50000}).catch(()=>{});
  await guide.waitForTimeout(1200);
  // All map versions expose a standard next button. This checks a real click changes
  // the tour state, not merely that a document was returned by a web server.
  let tour={available:false};
  const next=guide.locator('#btn-next');
  if(await next.count()){
   const readTour=()=>guide.evaluate(()=>({info:window.__guide?.info?window.__guide.info():{}, stopName:document.querySelector('#stop-name')?.textContent||''}));
   const info=await readTour();
   // Moving to the next attraction is not a page navigation.
   await next.first().click({noWaitAfter:true,timeout:20000});
   await guide.waitForTimeout(1800);
   const after=await readTour();
   tour={available:true,before:info,after,changed:JSON.stringify(info)!==JSON.stringify(after)};
   if(id==='shandong-guide'&&!tour.changed)throw Error('Next attraction did not change the visible stop name');
  }
  const state=await guide.evaluate(()=>({title:document.title,id:document.querySelector('meta[name="visit-china-id"]')?.content,loadingVisible:[...document.querySelectorAll('#loading,.loading')].some(el=>{let s=getComputedStyle(el);return s.display!=='none'&&Number(s.opacity)>0;}),canvas:[...document.querySelectorAll('canvas')].map(c=>({width:c.width,height:c.height,cssWidth:c.getBoundingClientRect().width,cssHeight:c.getBoundingClientRect().height})),navHome:!!document.querySelector('.visit-china-homebar'),guideAPI:!!window.__guide}));
  await screenshot(guide,id);
  results.guides[id]={...state,errors,failedRequests,tour,elapsed_ms:Date.now()-started};
  console.log(JSON.stringify({guide:id,...results.guides[id]},null,2));
 }catch(e){results.guides[id]={testError:String(e),errors,failedRequests};console.error('ERROR',id,String(e));}
 await guide.close();
}
await browser.close();
if(process.env.VISIT_REPORT)await fs.writeFile(path.resolve(process.env.VISIT_REPORT),JSON.stringify(results,null,2));
const failures=Object.entries(results.guides).filter(([id,r])=>r.testError||!r.canvas?.length||r.canvas.some(c=>!c.width||!c.height)||r.loadingVisible===undefined||r.loadingVisible||!r.navHome||r.errors.length||r.failedRequests.length||r.tour?.changed===false);
if(errors.length||badRequests.length||failures.length){console.error(JSON.stringify({home:results.home},null,2));process.exit(1);}
console.log(JSON.stringify({ok:true, home:results.home, guides:published.length}));
