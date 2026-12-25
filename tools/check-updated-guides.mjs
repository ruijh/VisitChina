import {chromium} from 'playwright';
const ids=process.env.SYNC_GUIDES.split(',');
const base=process.env.VISIT_BASE||'http://127.0.0.1:8088/VisitChina/';
const browser=await chromium.launch({headless:true,args:['--disable-dev-shm-usage']});
let failures=0;
for(const id of ids){
 const errors=[],failedRequests=[],checks=[];
 const context=await browser.newContext({viewport:{width:1440,height:1000},deviceScaleFactor:1});
 const page=await context.newPage();
 page.on('pageerror',e=>errors.push(e.message));
 page.on('console',m=>{if(m.type()==='error'&&!m.text().includes('net::ERR_CONNECTION_REFUSED'))errors.push(m.text())});
 page.on('requestfailed',r=>failedRequests.push({failure:r.failure()?.errorText,url:r.url()}));
 page.on('response',r=>{if(r.status()>=400)failedRequests.push({status:r.status(),url:r.url()})});
 page.setDefaultTimeout(15000);
 const check=(name,ok,evidence={})=>{checks.push({name,ok,...evidence});if(!ok)failures++;};
 try{
  await page.goto(base+'guide/'+id+'/',{waitUntil:'load',timeout:120000});
  await page.waitForTimeout(3000);
  const start=await page.evaluate(()=>({title:document.title,canvas:[...document.querySelectorAll('canvas')].some(c=>c.width>0&&c.height>0),loading:[...document.querySelectorAll('#loading,.loading')].some(e=>{const s=getComputedStyle(e);return s.display!=='none'&&Number(s.opacity)>0}),enhanced:!!document.querySelector('#visit-interaction'),nav:!!document.querySelector('.visit-china-homebar')}));
  check('canvas-ready',start.canvas&&!start.loading,start);
  check('host-navigation',start.nav);
  check('updated-script',start.enhanced);
  const listTab=page.locator('[data-tab="list"]').first();
  if(await listTab.count()){await listTab.click({noWaitAfter:true});await page.waitForTimeout(250);}
  const input=page.locator('.map-search input[type=search]');
  if(!['guangdong-guide','shandong-guide'].includes(id))check('search-present',await input.count()===1);
  if(await input.count()){
   await input.fill('__没有此景点__');await page.waitForTimeout(150);
   const empty=await page.locator('.map-empty').isVisible();
   const visible=await page.locator('#view-list button.item:not(.map-filtered):visible').count();
   check('search-no-match',empty&&visible===0,{empty,visible});
   await input.fill('');await page.waitForTimeout(150);
   const restored=await page.locator('#view-list button.item:not(.map-filtered):visible').count();
   check('search-clear-restores-items',restored>0,{restored});
  }
  const sources=page.locator('#map-sources');
  if(await sources.count()){await sources.locator('summary').click({noWaitAfter:true});check('sources-expand',await sources.getAttribute('open')!==null);await page.keyboard.press('Escape');}
  const next=page.locator('#btn-next');
  if(await next.count()){
   const read=()=>page.evaluate(()=>({name:document.querySelector('#stop-name')?.textContent||'',info:window.__guide?.info?.()||{}}));
   const before=await read();await next.click({noWaitAfter:true,timeout:30000});await page.waitForTimeout(600);const after=await read();
   check('next-station',JSON.stringify(before)!==JSON.stringify(after),{before,after});
  }
  await page.setViewportSize({width:390,height:844});await page.waitForTimeout(650);
  const mobile=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,horizontal:document.documentElement.scrollWidth>innerWidth+1}));
  check('mobile-no-page-overflow',!mobile.horizontal,mobile);
  const options=page.locator('#map-options');
  if(await options.isVisible()){
   await options.click({noWaitAfter:true});
   const state=await page.evaluate(()=>({expanded:document.querySelector('#map-options')?.getAttribute('aria-expanded'),open:document.querySelector('#app')?.classList.contains('options-open')}));
   check('mobile-tools-expand',state.expanded==='true'&&state.open,state);
  }
  const tabRect=await page.locator('[data-tab="list"]').first().boundingBox();check('host-does-not-obscure-tabs',!tabRect||tabRect.y>=48,{tabRect});
  await page.locator('.visit-china-homebar a').first().click({noWaitAfter:true});
  await page.waitForURL(url=>url.pathname.endsWith('/VisitChina/'),{timeout:30000});
  check('home-navigation',true);
 }catch(e){check('test-exception',false,{error:String(e)});}
 check('no-browser-errors',errors.length===0,{errors});
 check('no-failed-requests',failedRequests.length===0,{failedRequests});
 console.log(JSON.stringify({id,ok:checks.every(c=>c.ok),checks})); 
 await context.close();
}
await browser.close();
console.log(JSON.stringify({guides:ids.length,failures}));process.exitCode=failures?1:0;
