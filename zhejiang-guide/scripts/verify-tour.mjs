import puppeteer from "puppeteer-core";
import fs from "node:fs/promises";
import path from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";
const province="zhejiang";
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),"..");
const key="__"+province+"Map";
await fs.mkdir(path.join(root,"verify"),{recursive:true});
const report={province,date:new Date().toISOString(),pass:false,transitions:[],durationMs:0,errors:[]};
let browser;
const save=async()=>{const f=path.join(root,"verify","tour.next.json");await fs.writeFile(f,JSON.stringify(report,null,2));await fs.rename(f,path.join(root,"verify","tour-verification.json"));};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
try{
 const start=Date.now();
 browser=await puppeteer.launch({executablePath:"C:/Program Files/Google/Chrome/Application/chrome.exe",headless:true,timeout:90000,args:["--no-sandbox","--use-angle=swiftshader","--enable-unsafe-swiftshader","--enable-webgl","--ignore-gpu-blocklist"]});
 const page=await browser.newPage();
 await page.setViewport({width:1080,height:760,deviceScaleFactor:1});
 await page.emulateMediaFeatures([{name:"prefers-reduced-motion",value:"reduce"}]);
 page.on("pageerror",e=>report.errors.push(e.message));
 page.on("request",r=>{if(/^https?:/.test(r.url()))report.errors.push("外部运行请求："+r.url());});
 const url=pathToFileURL(path.join(root,"dist",province+"-3d-travel-map.html")).href;
 await page.goto(url,{waitUntil:"domcontentloaded",timeout:120000});
 await page.waitForFunction(k=>window[k]?.ready,key,null,{timeout:120000,polling:200});
 const total=await page.evaluate(k=>window[k].stops.length,key);
 if(total!==20)throw new Error("站点总数不是20");
 await page.click("#t-play");
 for(let i=0;i<total;i++){
  await page.waitForFunction(({k,i})=>window[k].state().tour.index===i&&window[k].pin(window[k].stops[i].id)?.glow>.995,{k,i},null,{timeout:120000,polling:200});
  const actual=await page.evaluate(k=>({id:window[k].state().activeId,expected:window[k].stops[window[k].state().tour.index].id,tour:window[k].state().tour,photo:document.querySelector("#ph-img")?.naturalWidth}),key);
  if(actual.id!==actual.expected||actual.tour.index!==i||actual.photo<400)throw new Error("第"+(i+1)+"站自动导览状态或照片错误");
  report.transitions.push({index:i,...actual});await save();console.log("自动到达",i+1,"/",total,actual.id);
  if(i<total-1)await page.waitForFunction(({k,i})=>window[k].state().tour.index>i,{k,i},null,{timeout:120000,polling:200});
 }
 await page.waitForFunction(k=>window[k].state().tour.phase==="done",key,null,{timeout:120000,polling:200});
 report.final=await page.evaluate(k=>window[k].state().tour,key);
 if(report.final.on||report.final.paused||report.final.index!==total-1)throw new Error("末站没有停止");
 await sleep(2000);
 report.stoppedStable=await page.evaluate(k=>window[k].state().tour,key);
 if(JSON.stringify(report.final)!==JSON.stringify(report.stoppedStable))throw new Error("末站停止后重新计时或继续运动");
 await page.screenshot({path:path.join(root,"verify","tour-complete.png")});
 report.durationMs=Date.now()-start;report.pass=report.errors.length===0;
}catch(e){report.errors.push(e.stack||e.message);report.pass=false;}finally{await save();if(browser)await browser.close();}
console.log(JSON.stringify({pass:report.pass,count:report.transitions.length,durationMs:report.durationMs,final:report.final,errors:report.errors}));
process.exitCode=report.pass?0:1;