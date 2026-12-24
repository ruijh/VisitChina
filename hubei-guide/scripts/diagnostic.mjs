import puppeteer from 'puppeteer-core';
import path from 'node:path';
import fs from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const province = root.includes('hubei-guide') ? 'hubei' : 'jiangxi';
const key = province === 'hubei' ? '__hubeiMap' : '__jiangxiMap';
const station = process.argv[2] || '';
const errors = [];
const browser = await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true, timeout:90000, args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
try {
 const page = await browser.newPage();
 await page.setViewport({width:1280,height:900,deviceScaleFactor:1});
 page.on('console', m => { if(['error','warn'].includes(m.type())) { errors.push(m.text()); console.log('CONSOLE',m.type(),m.text()); }});
 page.on('pageerror', e => { errors.push(e.stack); console.log('ERROR',e.stack); });
 await page.goto(pathToFileURL(path.join(root,'dist',province+'-3d-travel-map.html')).href,{waitUntil:'domcontentloaded',timeout:120000});
 await page.waitForFunction(k=>window[k]?.ready===true,{timeout:60000},key);
 console.log('初始化',await page.evaluate(k=>({title:document.title,ready:window[k].ready,gpu:window[k].gpu,quality:window[k].quality,stops:window[k].stops.length}),key));
 if(station){
  await page.click('#panel [data-tab="list"]');
  await page.click('#view-list .item[data-id="'+station+'"]');
  for(let i=0;i<2;i++){
   await page.waitForFunction(id=>window[key]?.pin(id)?.glow>.9,{timeout:6000},station).catch(()=>{});
   console.log('状态',await page.evaluate(({key,id})=>({ui:document.querySelector('#view-detail h2')?.textContent,state:window[key]?.state(),pin:window[key]?.pin(id),image:document.querySelector('#ph-img')?.naturalWidth}),{key,id:station}));
  }
 }
 await page.screenshot({path:path.join(root,'verify',station?'diagnose-'+station+'.png':'diagnose-start.png')});
} catch(e) {console.log('DIAGNOSTIC',e.stack);}
await fs.writeFile(path.join(root,'verify',station?'diagnose-'+station+'.json':'diagnose-start.json'),JSON.stringify({province,station,errors},null,2));
await browser.close();
