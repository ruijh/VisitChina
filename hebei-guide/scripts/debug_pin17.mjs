import puppeteer from 'puppeteer-core';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const url=pathToFileURL('E:/3D地图/hebei-guide/dist/hebei-3d-travel-map.html').href;
const browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,timeout:90000,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
const page=await browser.newPage();
await page.setViewport({width:1080,height:760,deviceScaleFactor:1});
await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);
page.setDefaultTimeout(90000);
const wait=(fn,arg=null,timeout=90000)=>page.waitForFunction(fn,{timeout,polling:200},arg);
await page.goto(url,{waitUntil:'domcontentloaded',timeout:120000});
await wait(()=>window.__hebeiMap?.ready===true);
await wait(()=>document.querySelector('#ph-img')?.complete&&document.querySelector('#ph-img').naturalWidth>=400);
await page.evaluate(()=>window.__hebeiMap.setAnim(false));
for (const [target,origin] of [['hebei_17','hebei_16'],['hebei_19','hebei_18']]) {
  console.log('=== target',target,'origin',origin,'===');
  await page.click('#panel [data-tab="list"]').catch(()=>{});
  await page.click('#view-list .item[data-id="'+origin+'"]');
  await wait(id=>window.__hebeiMap.state().activeId===id,origin);
  await wait(()=>window.__hebeiMap.state().settled);
  await page.click('#btn-reset');
  await wait(id=>window.__hebeiMap.state().activeId===id&&window.__hebeiMap.state().settled,origin);
  await page.click('#btn-close');
  await wait(()=>window.__hebeiMap.state().panelOpen===false&&window.__hebeiMap.state().settled);
  const info=await page.evaluate((target)=>{
    const app=window.__hebeiMap, p=app.pin(target), stops=app.stops;
    const all=stops.map(s=>({id:s.id,name:s.name,pin:app.pin(s.id)})).filter(x=>x.pin&&x.pin.screen).map(x=>({id:x.id,name:x.name,x:+x.pin.screen.x.toFixed(1),y:+x.pin.screen.y.toFixed(1),base:x.pin.baseScreen?{x:+x.pin.baseScreen.x.toFixed(1),y:+x.pin.baseScreen.y.toFixed(1)}:null}));
    const near=all.map(a=>({...a,d:Math.hypot(a.x-p.screen.x,a.y-p.screen.y)})).filter(a=>a.d<60).sort((a,b)=>a.d-b.d);
    const el=document.elementFromPoint(p.screen.x,p.screen.y);
    return {target,pin:{screen:p.screen,base:p.baseScreen,glow:p.glow,tier:p.tier},el:el?{tag:el.tagName,id:el.id,cls:el.className}:null,near};
  },target);
  console.log(JSON.stringify(info));
  const hx=info.pin.screen.x, hy=info.pin.screen.y;
  await page.mouse.move(hx,hy);
  await new Promise(r=>setTimeout(r,300));
  console.log('after move hoverId=', await page.evaluate(()=>window.__hebeiMap.state().hoverId));
  await page.mouse.click(hx,hy);
  await new Promise(r=>setTimeout(r,400));
  console.log('after click activeId=', await page.evaluate(()=>window.__hebeiMap.state().activeId),'panelOpen=',await page.evaluate(()=>window.__hebeiMap.state().panelOpen));
  // try click at stem midpoint
  const bx=info.pin.base?info.pin.base.x:null, by=info.pin.base?info.pin.base.y:null;
  if (bx) {
    await page.mouse.move((hx+bx)/2,(hy+by)/2);
    await new Promise(r=>setTimeout(r,300));
    console.log('after stem move hoverId=', await page.evaluate(()=>window.__hebeiMap.state().hoverId));
    await page.mouse.click((hx+bx)/2,(hy+by)/2);
    await new Promise(r=>setTimeout(r,400));
    console.log('after stem click activeId=', await page.evaluate(()=>window.__hebeiMap.state().activeId),'panelOpen=',await page.evaluate(()=>window.__hebeiMap.state().panelOpen));
  }
  if (await page.evaluate(()=>window.__hebeiMap.state().panelOpen)) { await page.click('#btn-close'); await wait(()=>!window.__hebeiMap.state().panelOpen&&window.__hebeiMap.state().settled); }
}
await browser.close();
