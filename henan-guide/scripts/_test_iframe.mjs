import puppeteer from 'puppeteer-core';
import { pathToFileURL } from 'node:url';
const CHROME='C:/Program Files/Google/Chrome/Application/chrome.exe';
const url=pathToFileURL('E:/3D地图/henan-guide/verify/iframe-test.html').href;
console.log('url',url);
const args=['--no-sandbox','--disable-setuid-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--use-gl=angle','--enable-webgl','--ignore-gpu-blocklist','--disable-gpu-sandbox','--allow-file-access-from-files','--no-first-run','--no-default-browser-check','--mute-audio'];
const b=await puppeteer.launch({executablePath:CHROME,headless:true,defaultViewport:{width:1360,height:860},protocolTimeout:120000,args});
const p=await b.newPage();
p.on('request',r=>console.log('REQ',r.url().slice(0,120)));
p.on('domcontentloaded',()=>console.log('EVENT domcontentloaded'));
p.on('load',()=>console.log('EVENT load'));
p.on('pageerror',e=>console.log('PAGEERR',String(e).slice(0,200)));
p.on('console',m=>console.log('CONSOLE',m.type(),m.text().slice(0,200)));
const t=Date.now();
try{ await p.goto(url,{waitUntil:'commit',timeout:25000}); console.log('goto ok',Date.now()-t); }catch(e){ console.log('goto ERR',Date.now()-t,String(e).slice(0,300)); }
console.log('frames',p.frames().map(f=>f.url().slice(0,100)));
try{ await p.close(); }catch(e){}
await b.close();
