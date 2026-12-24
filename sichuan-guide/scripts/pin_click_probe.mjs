import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
const out='E:/3D地图/sichuan-guide/verify/pin-click-probe.json';
const report={errors:[]};
let browser;
try{
browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader'],timeout:60000});
const page=await browser.newPage();
await page.setViewport({width:1080,height:760});
await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);
page.on('pageerror',e=>report.errors.push(e.message));
page.on('console',m=>{if(m.type()==='error')report.errors.push(m.text())});
await page.goto('file:///E:/3D%E5%9C%B0%E5%9B%BE/sichuan-guide/dist/sichuan-3d-travel-map.html',{waitUntil:'domcontentloaded',timeout:120000});
await page.waitForFunction(()=>window.__sichuanMap?.ready,{timeout:120000});
await page.evaluate(()=>{const a=window.__sichuanMap;a.setAnim(false);a.setPanelOpen(false);a.setCamera({target:{x:9.923117733032992,y:.6,z:-.23639910823226828},dist:98.44438237653972,theta:-.7675,phi:.7875});});
await new Promise(r=>setTimeout(r,2000));
report.state=await page.evaluate(()=>window.__sichuanMap.state());
report.pins=await page.evaluate(()=>window.__sichuanMap.stops.map(s=>window.__sichuanMap.pin(s.id)).filter(p=>p.screen&&p.baseScreen));
report.clicks=[];
for(const id of ['kuanzhai','wuhou']){
 const pos=await page.evaluate(id=>{const p=window.__sichuanMap.pin(id); const y=(p.screen.y+p.baseScreen.y)/2; return{id,x:p.screen.x,y,hit:document.elementFromPoint(p.screen.x,y)?.id};},id);
 await page.mouse.move(pos.x,pos.y); await new Promise(r=>setTimeout(r,600));
 const hover=await page.evaluate(()=>window.__sichuanMap.state().hoverId);
 await page.mouse.click(pos.x,pos.y);await new Promise(r=>setTimeout(r,1600));
 const selected=await page.evaluate(()=>window.__sichuanMap.state().activeId);
 report.clicks.push({...pos,hover,selected,pass:selected===id});
 console.log('PIN CLICK',JSON.stringify(report.clicks.at(-1)));
 await fs.writeFile(out,JSON.stringify(report,null,2));
}
await page.screenshot({path:'E:/3D地图/sichuan-guide/verify/pin-click-probe.png'});
report.pass=report.clicks.every(c=>c.pass)&&report.errors.length===0;
}catch(e){report.errors.push(e.stack||e.message);report.pass=false;}
await fs.writeFile(out,JSON.stringify(report,null,2));
if(browser)await browser.close();
console.log(JSON.stringify({pass:report.pass,clicks:report.clicks,errors:report.errors},null,2));process.exitCode=report.pass?0:1;
