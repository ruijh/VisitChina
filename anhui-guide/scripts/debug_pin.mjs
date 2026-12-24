import puppeteer from 'puppeteer-core';
import {pathToFileURL} from 'node:url';
const url=pathToFileURL('E:/3D地图/anhui-guide/dist/anhui-3d-travel-map.html').href;
const browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,timeout:60000,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
const page=await browser.newPage();
await page.setViewport({width:1080,height:760,deviceScaleFactor:1});
await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);
page.setDefaultTimeout(20000);
const wait=(fn,arg=null,timeout=25000)=>page.waitForFunction(fn,{timeout,polling:200},arg);
const pause=ms=>new Promise(r=>setTimeout(r,ms));
await page.goto(url,{waitUntil:'domcontentloaded',timeout:90000});
await wait(()=>window.__anhuiMap?.ready===true);
await pause(500);
await page.evaluate(()=>window.__anhuiMap.setAnim(false));
await page.evaluate(()=>document.getElementById('btn-close').click());
await wait(()=>window.__anhuiMap.state().panelOpen===false);
await page.evaluate(()=>document.getElementById('btn-reset').click());
await wait(()=>window.__anhuiMap.state().settled===true);
await pause(500);
const info=await page.evaluate(()=>{
  const app=window.__anhuiMap, st=app.state();
  const pins=app.stops.map(s=>{const p=app.pin(s.id);return p&&p.screen?{id:s.id,name:s.name,hx:+p.screen.x.toFixed(1),hy:+p.screen.y.toFixed(1),bx:p.baseScreen?+p.baseScreen.x.toFixed(1):null,by:p.baseScreen?+p.baseScreen.y.toFixed(1):null}:null}).filter(Boolean);
  return {activeId:st.activeId,cam:st.cam,pins};
});
console.log('ACTIVE',info.activeId,'CAM',JSON.stringify(info.cam),'pins',info.pins.length);
console.log('PINS',JSON.stringify(info.pins.slice(0,20)));
const cands=info.pins.filter(p=>p.hx>24&&p.hx<1056&&p.hy>24&&p.hy<664).slice(0,6);
for(const p of cands){
  const before=await page.evaluate(()=>window.__anhuiMap.state().activeId);
  const hx=p.hx,hy=(p.hy+p.by)/2;
  await page.mouse.move(hx-3,hy-2);await pause(100);
  await page.mouse.move(hx,hy);await pause(200);
  let hv=await page.evaluate(()=>({h:window.__anhuiMap.state().hoverId,pt:document.getElementById('gl').classList.contains('pointing')}));
  await page.mouse.click(hx,hy);
  await pause(250);
  let after=await page.evaluate(()=>window.__anhuiMap.state().activeId);
  console.log('TRY',p.id,'point',hx.toFixed(1),hy.toFixed(1),'before',before,'hover',hv.h,hv.pt,'after',after);
  if(after===p.id){
    await page.evaluate(()=>document.getElementById('btn-reset').click());
    await wait(()=>window.__anhuiMap.state().settled===true).catch(()=>{});
    await pause(300);
  } else {
    // try head point once
    await page.mouse.move(p.hx,p.hy);await pause(200);
    const hv2=await page.evaluate(()=>window.__anhuiMap.state().hoverId);
    await page.mouse.click(p.hx,p.hy);await pause(250);
    console.log('  HEAD',p.hx,p.hy,'hover',hv2,'after',await page.evaluate(()=>window.__anhuiMap.state().activeId));
  }
}
await browser.close();console.log('done');