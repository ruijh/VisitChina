import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
const prov='sichuan', root='E:/3D地图/sichuan-guide', appkey='__sichuanMap';
const file='file:///E:/3D%E5%9C%B0%E5%9B%BE/sichuan-guide/dist/sichuan-3d-travel-map.html';
const out=root+'/verify/collapsed-controls-v2.json';
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const result={province:prov,date:new Date().toISOString(),artifact:root+'/dist/sichuan-3d-travel-map.html',method:'独立Chrome进程；真实鼠标；逐项读取相机与选站状态',checks:{},errors:[],network:[]};
let browser;
async function capture(p,label){result.checks[label]=await p.evaluate(k=>window[k].state(),appkey);await fs.writeFile(out,JSON.stringify(result,null,2));console.log(label,JSON.stringify(result.checks[label]));}
async function moved(p,k,field,previous){await p.waitForFunction(({k,field,previous})=>Math.abs(window[k].state().cam[field]-previous)>.1,{timeout:20000,polling:250},{k,field,previous});await pause(800);}
try{
 browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,timeout:60000,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 const p=await browser.newPage();await p.setViewport({width:1080,height:760});
 await p.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);
 p.setDefaultTimeout(60000);
 p.on('pageerror',e=>result.errors.push(e.message));p.on('console',m=>{if(m.type()==='error')result.errors.push(m.text())});
 await p.setRequestInterception(true);p.on('request',r=>{if(/^http/.test(r.url())){result.network.push(r.url());r.abort().catch(()=>{});}else r.continue().catch(()=>{});});
 await p.goto(file,{waitUntil:'domcontentloaded',timeout:120000});
 await p.waitForFunction(k=>window[k]?.ready,{timeout:120000,polling:250},appkey);
 await p.evaluate(k=>{window[k].setAnim(false);window[k].setPanelOpen(false);window[k].setCamera({target:{x:0,y:.6,z:2},dist:120,theta:-.3,phi:.9});},appkey);
 await pause(800);await p.evaluate(()=>document.getElementById('gl').scrollIntoView({block:'start'}));
 const hit=await p.evaluate(()=>document.elementFromPoint(460,410)?.id);console.log('canvas element hit',hit);if(hit!=='gl')throw new Error('测试位置未命中Canvas');
 await capture(p,'before');
 await p.mouse.move(460,410);await p.mouse.down();await p.mouse.move(365,465,{steps:12});await capture(p,'panGoal');await p.mouse.up();await pause(1500);await capture(p,'pan');
 const pd=Math.hypot(result.checks.pan.cam.target[0]-result.checks.before.cam.target[0],result.checks.pan.cam.target[2]-result.checks.before.cam.target[2]);result.checks.panDistance=pd;
 await p.mouse.move(460,410);await p.mouse.wheel({deltaY:-180});await pause(1500);await capture(p,'zoom');
 await p.mouse.move(700,400);await p.mouse.down({button:'right'});await p.mouse.move(785,425,{steps:12});await capture(p,'rotationGoal');await p.mouse.up({button:'right'});await pause(1500);await capture(p,'rotation');
 const hits=[];
 for(const id of ['kuanzhai','wuhou']){
  const point=await p.evaluate(({k,id})=>{const pin=window[k].pin(id),c=document.getElementById('gl'),y=(pin.screen.y+pin.baseScreen.y)/2;return{x:pin.screen.x,y,target:document.elementFromPoint(pin.screen.x,y)?.id,zoom:window[k].state().cam.dist};},{k:appkey,id});
  console.log('pin candidate',id,point);if(point.target!=='gl')throw new Error('未命中真实图钉画布 '+id);
  await p.mouse.click(point.x,point.y);await p.waitForFunction(({k,id})=>window[k].state().activeId===id,{timeout:20000,polling:250},{k:appkey,id});
  const chosen=await p.evaluate(k=>window[k].state().activeId,appkey);hits.push({...point,id,selected:chosen,pass:chosen===id});
 }
 result.checks.adjacentPinHits=hits;
 await p.screenshot({path:root+'/verify/collapsed-controls-v2.png'});
 result.pass=pd>1&&result.checks.zoom.cam.dist<result.checks.pan.cam.dist&&Math.abs(result.checks.rotation.cam.theta-result.checks.zoom.cam.theta)>.1&&hits.every(h=>h.pass)&&!result.errors.length&&!result.network.length;
}catch(e){result.errors.push(e.stack||e.message);result.pass=false;}
await fs.writeFile(out,JSON.stringify(result,null,2));if(browser)await browser.close();console.log(JSON.stringify({pass:result.pass,errors:result.errors,network:result.network},null,2));process.exitCode=result.pass?0:1;
