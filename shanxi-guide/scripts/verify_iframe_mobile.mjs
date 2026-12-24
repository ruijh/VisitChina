import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
import path from'node:path';
import{createHash}from'node:crypto';
import{fileURLToPath,pathToFileURL}from'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const target=path.join(root,'dist','shanxi-3d-travel-map.html'),url=pathToFileURL(target).href;
const report={date:new Date().toISOString(),target,sha256:createHash('sha256').update(await fs.readFile(target)).digest('hex'),errors:[],denied:[]};
let browser;
function observe(page){page.on('pageerror',e=>report.errors.push(e.message));page.on('console',m=>{if(m.type()==='error')report.errors.push(m.text());});page.on('request',r=>{if(/^https?:/i.test(r.url()))report.denied.push(r.url());});}
try{
 console.log('iframe/mobile verification',report.sha256);
 browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,timeout:90000,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
 const framePage=await browser.newPage();await framePage.setViewport({width:1080,height:760,deviceScaleFactor:1});observe(framePage);
 await framePage.goto(pathToFileURL(path.join(root,'verify','iframe-test.html')).href,{waitUntil:'domcontentloaded',timeout:120000});
 const child=framePage.frames().find(f=>f.url()===url);if(!child)throw Error('没有目标iframe');
 await child.waitForFunction(()=>window.__shanxiMap?.ready===true,{timeout:120000,polling:200});
 await child.click('#panel [data-tab="list"]');await child.click('#view-list .item[data-id="shanxi_04"]');
 await child.waitForFunction(()=>window.__shanxiMap.state().activeId==='shanxi_04',{timeout:90000,polling:200});
 report.iframe=await child.evaluate(()=>({ready:window.__shanxiMap.ready,station:window.__shanxiMap.state().activeId,canvasWidth:document.getElementById('gl').clientWidth,photo:document.querySelector('#ph-img').naturalWidth}));
 if(report.iframe.station!=='shanxi_04'||report.iframe.canvasWidth<800||report.iframe.photo<400)throw Error('iframe断言失败');
 await child.evaluate(()=>window.__shanxiMap.setAnim(false));await framePage.screenshot({path:path.join(root,'verify','iframe.png')});await framePage.close();
 const page=await browser.newPage();await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);await page.setViewport({width:390,height:844,deviceScaleFactor:1,isMobile:true,hasTouch:true});observe(page);
 await page.setRequestInterception(true);page.on('request',r=>{if(/^https?:/i.test(r.url()))r.abort();else r.continue();});
 await page.goto(url,{waitUntil:'domcontentloaded',timeout:120000});await page.waitForFunction(()=>window.__shanxiMap?.ready===true,{timeout:120000,polling:200});
 await page.tap('#panel [data-tab="list"]');await page.tap('#view-list .item[data-id="shanxi_02"]');
 await page.waitForFunction(()=>window.__shanxiMap.state().activeId==='shanxi_02',{timeout:90000,polling:200});await page.waitForFunction(()=>document.querySelector('#ph-img')?.complete&&document.querySelector('#ph-img').naturalWidth>=400,{timeout:90000,polling:200});
 report.mobile=await page.evaluate(()=>({overflow:document.documentElement.scrollWidth>innerWidth,canvasWidth:document.getElementById('gl').clientWidth,photo:document.querySelector('#ph-img').naturalWidth,active:window.__shanxiMap.state().activeId,touch:navigator.maxTouchPoints}));
 if(report.mobile.overflow||report.mobile.photo<400||report.mobile.active!=='shanxi_02'||report.mobile.touch<1)throw Error('移动触控断言失败');
 await page.screenshot({path:path.join(root,'verify','mobile.png')});report.pass=report.errors.length===0&&report.denied.length===0;
} catch(e){report.pass=false;report.errors.push(e.stack||e.message);}finally{if(browser)await browser.close();await fs.writeFile(path.join(root,'verify','iframe-mobile-final.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));}
process.exitCode=report.pass?0:1;
