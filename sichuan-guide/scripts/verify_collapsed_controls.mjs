import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const root=path.resolve('E:/3D地图/sichuan-guide'),key='__sichuanMap';
const target=path.join(root,'dist/sichuan-3d-travel-map.html'),url=pathToFileURL(target).href;
const report={province:'sichuan',target,checks:{},errors:[],externalRequests:[],note:'单独在相机已稳定且保留平移余量的位置复测，不改变地图运行代码。原生大套的固定坐标用例记录在report.json。'};
const wait=(p,fn,arg=null,timeout=60000)=>p.waitForFunction(fn,{timeout,polling:250},arg);
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function snap(page,label){const state=await page.evaluate(()=>({state:window.__sichuanMap.state(),target:document.elementFromPoint(460,410)?.outerHTML?.slice(0,400),hit:document.elementFromPoint(460,410)?.id}));report.checks[label]=state;fs.writeFile(path.join(root,'verify/collapsed-controls-report.json'),JSON.stringify(report,null,2)).catch(()=>{});console.log(label,JSON.stringify(state));}
let browser;
try{
 browser=await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,timeout:90000,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
 const page=await browser.newPage();
 await page.setViewport({width:1080,height:760,deviceScaleFactor:1});
 page.on('pageerror',e=>report.errors.push(e.message));
 page.on('console',m=>{if(m.type()==='error')report.errors.push(m.text())});
 await page.setRequestInterception(true);
 page.on('request',req=>{if(/^https?:/i.test(req.url())){report.externalRequests.push(req.url());req.abort();}else req.continue();});
 await page.goto(url,{waitUntil:'domcontentloaded',timeout:90000});
 await wait(page,k=>window[k]?.ready===true,key,120000);
 await page.evaluate(k=>{window[k].setAnim(false);window[k].setPanelOpen(false);window[k].setCamera({target:{x:0,y:0.6,z:2},dist:120,theta:-0.3,phi:0.9});},key);
 await wait(page,k=>window[k].state().settled,key);
 await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'}]);
 await page.evaluate(()=>{window.evlog=[];for(const n of ['pointerdown','pointermove','pointerup','wheel','contextmenu'])document.addEventListener(n,e=>window.evlog.push({n,target:e.target.id||e.target.className,x:e.clientX,y:e.clientY,button:e.button}),true)});
 const before=await page.evaluate(k=>window[k].state(),key); await snap(page,'before');
 await page.mouse.move(460,410);await page.mouse.down();await snap(page,'down');await page.mouse.move(390,470,{steps:8});await snap(page,'move');await page.mouse.up();await snap(page,'up');
 await wait(page,k=>Math.hypot(window[k].state().cam.goalTarget[0],window[k].state().cam.goalTarget[2]-2)>3&&window[k].state().settled,key,180000);
 const drag=await page.evaluate(k=>window[k].state(),key);
 await page.mouse.wheel({deltaY:-160});
 await wait(page,k=>window[k].state().cam.dist<drag.cam.dist-10&&window[k].state().settled,key);
 const zoom=await page.evaluate(k=>window[k].state(),key);
 await page.mouse.move(790,420);await page.mouse.down({button:'right'});await page.mouse.move(850,405,{steps:8});await page.mouse.up({button:'right'});
 await wait(page,k=>Math.abs(window[k].state().cam.theta-zoom.cam.theta)>.1&&window[k].state().settled,key);
 const rot=await page.evaluate(k=>window[k].state(),key);
 report.checks.controls={closed:!before.panelOpen,panBefore:before.cam.goalTarget,panAfter:drag.cam.goalTarget,pan:Math.hypot(drag.cam.target[0]-before.cam.target[0],drag.cam.target[2]-before.cam.target[2]),zoomBefore:drag.cam.dist,zoomAfter:zoom.cam.dist,rotationBefore:zoom.cam.theta,rotationAfter:rot.cam.theta};
 const hits=[];
 for(const id of ['kuanzhai','wuhou']){
  await wait(page,k=>window[k].state().settled,key);
  const p=await page.evaluate(({k,id})=>{const app=window[k],p=app.pin(id),c=document.getElementById('gl');if(!p?.screen||!p.baseScreen)return null;const y=(p.screen.y+p.baseScreen.y)/2;return{id,x:p.screen.x,y,visible:p.screen.x>20&&p.screen.x<innerWidth-20&&y>20&&y<innerHeight-60&&document.elementFromPoint(p.screen.x,y)===c,screen:p.screen,base:p.baseScreen}}, {k:key,id});
  if(!p?.visible)throw new Error('真实图钉不可见 '+id+' '+JSON.stringify(p));
  await page.mouse.click(p.x,p.y);
  await wait(page,({k,id})=>window[k].state().activeId===id,{k:key,id},15000);
  const selected=await page.evaluate(k=>window[k].state().activeId,key);
  hits.push({...p,selected,pass:selected===id});
 }
 report.checks.adjacentPinHits=hits;
 await page.screenshot({path:path.join(root,'verify/collapsed-controls.png')});
 const c=report.checks.controls;
 report.pass=c.closed&&c.pan>=1&&c.zoomAfter<c.zoomBefore-10&&Math.abs(c.rotationAfter-c.rotationBefore)>.1&&hits.length===2&&hits.every(h=>h.pass)&&report.errors.length===0&&report.externalRequests.length===0;
 if(!report.pass)report.errors.push('收起侧栏操作或相邻命中率未通过');
}catch(e){report.errors.push(e.stack||e.message);report.pass=false}finally{await fs.writeFile(path.join(root,'verify/collapsed-controls-report.json'),JSON.stringify(report,null,2));if(browser)await browser.close();console.log(JSON.stringify({pass:report.pass,checks:report.checks,errors:report.errors,externalRequests:report.externalRequests}));process.exitCode=report.pass?0:1;}
