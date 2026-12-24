import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const province=root.includes('gansu-guide')?'gansu':'sichuan',key='__'+province+'Map';
const url=pathToFileURL(path.join(root,'dist',province+'-3d-travel-map.html')).href,out=path.join(root,'verify');
await fs.mkdir(out,{recursive:true});
const report={province,date:new Date().toISOString(),checks:{},errors:[],externalRequests:[]};
const wait=(page,fn,arg=null,timeout=90000)=>page.waitForFunction(fn,{timeout,polling:250},arg);
let browser;
function setup(page){page.on('pageerror',e=>report.errors.push(e.message));page.on('console',m=>{if(m.type()==='error')report.errors.push(m.text())});}
async function isolate(page){
 await page.setRequestInterception(true);
 await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);
 page.on('request',r=>{if(/^https?:/i.test(r.url())){report.externalRequests.push(r.url());r.abort().catch(()=>{});}else r.continue().catch(()=>{});});
}
try{
 browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,timeout:90000,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
 const iframe=await browser.newPage();
 await iframe.setViewport({width:1080,height:760,deviceScaleFactor:1});setup(iframe);await isolate(iframe);
 await fs.writeFile(path.join(out,'iframe-test.html'),'<!doctype html><meta charset="utf-8"><body style="margin:0"><iframe src="'+url+'" style="border:0;width:100%;height:760px"></iframe></body>');
 console.log('iframe:test-start');
 await iframe.goto(pathToFileURL(path.join(out,'iframe-test.html')).href,{waitUntil:'domcontentloaded',timeout:90000});
 const child=iframe.frames().find(f=>f.url()===url);
 if(!child)throw new Error('iframe-child-missing');
 await wait(child,k=>window[k]?.ready===true,key,120000);
 await child.evaluate(k=>window[k].setAnim(false),key);
 await child.click('#panel [data-tab="list"]');
 const id3=await child.evaluate(k=>window[k].stops[3].id,key); await child.click('#view-list .item[data-id="'+id3+'"]');
 await wait(child,k=>window[k].state().activeId===window[k].stops[3].id,key);
 await wait(child,()=>document.querySelector('#ph-img')?.complete&&document.querySelector('#ph-img').naturalWidth>=400);
 report.checks.iframe=await child.evaluate(k=>({id:window[k].state().activeId,expected:window[k].stops[3].id,width:document.querySelector('#gl').clientWidth,panelOpen:window[k].state().panelOpen,photo:document.querySelector('#ph-img').naturalWidth}),key);
 await iframe.screenshot({path:path.join(out,'iframe.png')});
 console.log('iframe:test-done',report.checks.iframe);
 await iframe.close();
 if(process.env.RENDER_ONLY==='1'){report.pass=!report.externalRequests.length&&report.checks.iframe.id===report.checks.iframe.expected&&report.checks.iframe.photo>=400;}
 else {
 const mobile=await browser.newPage();
 await mobile.setViewport({width:390,height:844,deviceScaleFactor:1,isMobile:true,hasTouch:true});setup(mobile);await isolate(mobile);
 console.log('mobile:test-start');
 await mobile.goto(url,{waitUntil:'domcontentloaded',timeout:90000});
 await wait(mobile,k=>window[k]?.ready===true,key,120000);
 await mobile.evaluate(k=>window[k].setAnim(false),key);
 await mobile.tap('#panel [data-tab="list"]');
 const id1=await mobile.evaluate(k=>window[k].stops[1].id,key); await mobile.tap('#view-list .item[data-id="'+id1+'"]');
 await wait(mobile,k=>window[k].state().activeId===window[k].stops[1].id,key);
 await wait(mobile,()=>document.querySelector('#ph-img')?.complete&&document.querySelector('#ph-img').naturalWidth>=400);
 report.checks.mobile=await mobile.evaluate(k=>({id:window[k].state().activeId,expected:window[k].stops[1].id,width:innerWidth,docWidth:document.documentElement.scrollWidth,canvas:document.querySelector('#gl').clientWidth,photo:document.querySelector('#ph-img').naturalWidth,touch:navigator.maxTouchPoints}),key);
 await mobile.screenshot({path:path.join(out,'mobile.png')});
 console.log('mobile:test-done',report.checks.mobile);
 report.checks.mobileOverflow=report.checks.mobile.docWidth>report.checks.mobile.width;
 report.pass=!report.externalRequests.length&&report.checks.iframe.id===report.checks.iframe.expected&&report.checks.iframe.photo>=400&&report.checks.mobile.id===report.checks.mobile.expected&&report.checks.mobile.photo>=400&&report.checks.mobile.touch>=1;
 if(report.checks.mobile.docWidth>390)report.errors.push('mobile document overflows viewport');
 }
}catch(e){report.errors.push(e.stack||e.message)}finally{
 report.pass=!!report.pass&&report.errors.length===0;
 await fs.writeFile(path.join(out,'embed-mobile-report.json'),JSON.stringify(report,null,2),{flag:'w'});
 if(browser)await browser.close();console.log(JSON.stringify({pass:report.pass,checks:report.checks,errors:report.errors,externalRequests:report.externalRequests}));process.exitCode=report.pass?0:1;
}
