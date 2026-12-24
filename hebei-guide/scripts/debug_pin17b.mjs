import puppeteer from 'puppeteer-core';
import {pathToFileURL} from 'node:url';
const url=pathToFileURL('E:/3D地图/hebei-guide/dist/hebei-3d-travel-map.html').href;
const log=(...a)=>console.log(...a);
const browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,timeout:60000,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
const page=await browser.newPage();
await page.setViewport({width:1080,height:760,deviceScaleFactor:1});
await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);
page.setDefaultTimeout(20000);
const wait=(fn,arg=null,timeout=25000)=>page.waitForFunction(fn,{timeout,polling:200},arg);
await page.goto(url,{waitUntil:'domcontentloaded',timeout:90000});
await wait(()=>window.__hebeiMap?.ready===true);
await wait(()=>document.querySelector('#ph-img')?.complete&&document.querySelector('#ph-img').naturalWidth>=400);
await page.evaluate(()=>window.__hebeiMap.setAnim(false));
log('ready');
const target='hebei_17', origin='hebei_16';
await page.click('#panel [data-tab="list"]');
await page.click('#view-list .item[data-id="'+origin+'"]');
await wait(id=>window.__hebeiMap.state().activeId===id,origin);
await wait(()=>window.__hebeiMap.state().settled);
await page.click('#btn-reset');
await wait(id=>window.__hebeiMap.state().activeId===id&&window.__hebeiMap.state().settled,origin);
await page.click('#btn-close');
await wait(()=>window.__hebeiMap.state().panelOpen===false&&window.__hebeiMap.state().settled);
log('state ready');
const info=await page.evaluate((target)=>{
  const app=window.__hebeiMap, p=app.pin(target);
  const all=app.stops.map(s=>{const q=app.pin(s.id);return q&&q.screen?{id:s.id,x:+q.screen.x.toFixed(1),y:+q.screen.y.toFixed(1)}:null}).filter(Boolean);
  const near=all.map(a=>({id:a.id,x:a.x,y:a.y,d:+Math.hypot(a.x-p.screen.x,a.y-p.screen.y).toFixed(1)})).sort((a,b)=>a.d-b.d).slice(0,5);
  const el=document.elementFromPoint(p.screen.x,p.screen.y);
  return {screen:p.screen,base:p.baseScreen,glow:p.glow,tier:p.tier,el:el?el.tagName+'#'+el.id+'.'+el.className:null,near};
},target);
log('INFO',JSON.stringify(info));
const hx=info.screen.x, hy=info.screen.y;
await page.mouse.move(hx,hy);
await new Promise(r=>setTimeout(r,250));
log('HOVER head', await page.evaluate(()=>window.__hebeiMap.state().hoverId));
await page.mouse.click(hx,hy);
await new Promise(r=>setTimeout(r,300));
log('CLICK head active', await page.evaluate(()=>window.__hebeiMap.state().activeId), 'panel', await page.evaluate(()=>window.__hebeiMap.state().panelOpen));
if (info.base) {
  const mx=(hx+info.base.x)/2, my=(hy+info.base.y)/2;
  if (await page.evaluate(()=>window.__hebeiMap.state().panelOpen)) { await page.click('#btn-close'); await wait(()=>!window.__hebeiMap.state().panelOpen&&window.__hebeiMap.state().settled); }
  await page.mouse.move(mx,my); await new Promise(r=>setTimeout(r,250));
  log('HOVER stem', await page.evaluate(()=>window.__hebeiMap.state().hoverId));
  await page.mouse.click(mx,my); await new Promise(r=>setTimeout(r,300));
  log('CLICK stem active', await page.evaluate(()=>window.__hebeiMap.state().activeId), 'panel', await page.evaluate(()=>window.__hebeiMap.state().panelOpen));
}
await browser.close(); log('done');
