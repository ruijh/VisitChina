import puppeteer from 'puppeteer-core';import {pathToFileURL} from 'node:url';
const browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage();await page.setViewport({width:1080,height:760});await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);page.on('pageerror', e=>console.log('PAGEERR',e.message));await page.goto(pathToFileURL('E:/3D地图/hebei-guide/dist/hebei-3d-travel-map.html').href);await page.waitForFunction(()=>window.__hebeiMap?.ready,{timeout:90000});await new Promise(r=>setTimeout(r,3000));
for(const cmd of ['pin','photo','state']){let o=await page.evaluate(m=>{const a=window.__hebeiMap;return {state:a.state(),photo:a.photo(),p:a.pin('hebei_01'),image:[document.querySelector('#ph-img')?.complete,document.querySelector('#ph-img')?.naturalWidth,document.querySelector('#ph-img')?.naturalHeight],readySrc:document.querySelector('#ph-img')?.src.slice(0,40)}});console.log(cmd,JSON.stringify(o));break;}
await page.click('#panel [data-tab="list"]'); await page.click('#view-list .item[data-id="hebei_01"]');
console.log('afterList',await page.evaluate(()=>window.__hebeiMap.state()));
await page.click('#btn-close');
for(let i=0;i<4;i++){await new Promise(r=>setTimeout(r,1000));console.log('closed',i,await page.evaluate(()=>window.__hebeiMap.state()));}
await page.screenshot({path:'E:/3D地图/hebei-guide/verify/first-debug.png'});await browser.close();
process.exit(0);
