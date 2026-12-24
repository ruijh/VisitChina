import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
const browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader'],timeout:60000});
const p=await browser.newPage();await p.setViewport({width:1080,height:760});await p.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);
const errors=[];p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
await p.goto('file:///E:/3D%E5%9C%B0%E5%9B%BE/sichuan-guide/dist/sichuan-3d-travel-map.html',{waitUntil:'domcontentloaded',timeout:90000});
await p.waitForFunction(()=>window.__sichuanMap?.ready,{timeout:120000});
await p.evaluate(()=>{const a=window.__sichuanMap;a.setAnim(false);a.setPanelOpen(false);a.setCamera({target:{x:9.923117733032992,y:.6,z:-.23639910823226828},dist:98.44438237653972,theta:-.7675,phi:.7875});});
await new Promise(r=>setTimeout(r,3000));
const report=await p.evaluate(()=>{const a=window.__sichuanMap;return{state:a.state(),pins:['kuanzhai','wuhou','chengdu_museum','dcaotang','qingcheng','emer'].map(id=>({id,...a.pin(id)})),hits:[['kuanzhai',532.3991978293859,290.86050196814665]].map(([id,x,y])=>{const rect=p.getBoundingClientRect?.();return{id,x,y,target:document.elementFromPoint(x,y)?.outerHTML}})}});
console.log(JSON.stringify(report,null,2));
const candidates=['kuanzhai','wuhou'];const results=[];
for(const id of candidates){const pt=await p.evaluate(id=>{const pin=window.__sichuanMap.pin(id),y=(pin.screen.y+pin.baseScreen.y)/2;return{x:pin.screen.x,y}},id);await p.mouse.click(pt.x,pt.y);await new Promise(r=>setTimeout(r,2000));const after=await p.evaluate(()=>window.__sichuanMap.state());results.push({id,pt,after,pin:await p.evaluate(id=>window.__sichuanMap.pin(id),id)});console.log('CLICK',JSON.stringify(results.at(-1)));await p.evaluate(()=>window.__sichuanMap.goto(0));await new Promise(r=>setTimeout(r,1500));}
await p.screenshot({path:'E:/3D地图/sichuan-guide/verify/pin-diagnostic.png'});
await fs.writeFile('E:/3D地图/sichuan-guide/verify/pin-diagnostic.json',JSON.stringify({report,results,errors},null,2));await browser.close();process.exitCode=errors.length?1:0;
