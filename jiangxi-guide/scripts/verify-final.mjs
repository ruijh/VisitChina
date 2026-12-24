import puppeteer from 'puppeteer-core';
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import sharp from 'sharp';
const root = 'E:/3D地图/jiangxi-guide', key = '__jiangxiMap', dataset = '__JIANGXI_DATA__';
const target = path.join(root, 'dist', 'jiangxi-3d-travel-map.html');
const url = pathToFileURL(target).href, out = path.join(root, 'verify');
const wait = (p, fn, arg = null, timeout = 90000) => p.waitForFunction(fn, {timeout, polling: 200}, arg);
const pause = ms => new Promise(r=>setTimeout(r, ms));
const report = {province:'jiangxi', target, purpose:'末段真实交互回归；与当前HTML已完成的十九站逐站报告合并', checks:{}, denied:[], errors:[], issues:[]};
const fail=s=>report.issues.push(s);let browser;
function watch(p, block=false) {
 p.setDefaultTimeout(90000);
 p.on('pageerror',e=>report.errors.push(e.message));
 p.on('console',m=>{if(m.type()==='error')report.errors.push(m.text())});
 p.on('request',r=>{if(!block)return;if(/^https?:/i.test(r.url())){report.denied.push(r.url());r.abort()}else r.continue()});
 return block?p.setRequestInterception(true):null;
}
try {
 browser = await puppeteer.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,timeout:90000,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
 const page=await browser.newPage();await page.setViewport({width:1080,height:760,deviceScaleFactor:1});await watch(page,true);
 await page.goto(url,{waitUntil:'domcontentloaded',timeout:120000});await wait(page,k=>window[k]?.ready===true,key,120000);
 await page.evaluate(k=>{window[k].setAnim(false);window[k].setCamera({target:{x:0,y:0.6,z:2},dist:120,theta:-0.3,phi:0.9})},key);
 await wait(page,k=>window[k].state().settled===true,key);await pause(700);
 const a=await sharp(await page.screenshot()).raw().toBuffer({resolveWithObject:true});await pause(350);const b=await sharp(await page.screenshot()).raw().toBuffer({resolveWithObject:true});let changed=0;
 for(let i=0;i<a.data.length;i+=a.info.channels)if(Math.abs(a.data[i]-b.data[i])+Math.abs(a.data[i+1]-b.data[i+1])+Math.abs(a.data[i+2]-b.data[i+2])>30)changed++;
 report.checks.stillPixel=changed;if(changed)fail('静帧变化');
 await page.click('#btn-close');await wait(page,k=>window[k].state().panelOpen===false,key);await pause(700);
 const before=await page.evaluate(k=>window[k].state(),key);
 await page.mouse.move(460,410);await page.mouse.down();await page.mouse.move(610,465,{steps:8});await page.mouse.up();await pause(700);
 const drag=await page.evaluate(k=>window[k].state(),key);await page.mouse.wheel({deltaY:-500});await pause(700);
 const zoom=await page.evaluate(k=>window[k].state(),key);await page.mouse.move(550,420);await page.mouse.down({button:'right'});await page.mouse.move(670,475,{steps:8});await page.mouse.up({button:'right'});await pause(700);
 const rot=await page.evaluate(k=>window[k].state(),key);
 report.checks.collapsed={closed:!before.panelOpen,pan:Math.hypot(drag.cam.target[0]-before.cam.target[0],drag.cam.target[2]-before.cam.target[2]),zoomBefore:drag.cam.dist,zoomAfter:zoom.cam.dist,rotationBefore:zoom.cam.theta,rotationAfter:rot.cam.theta};
 if(before.panelOpen||report.checks.collapsed.pan<1||zoom.cam.dist>=drag.cam.dist||Math.abs(rot.cam.theta-zoom.cam.theta)<.02)fail('收起侧栏操作失败');
 report.checks.clickTarget=await page.evaluate(k=>{const canvas=document.getElementById('gl'),active=window[k].state().activeId;for(const s of window[k].stops){if(s.id===active)continue;const p=window[k].pin(s.id);if(!p.screen||!p.baseScreen)continue;const y=(p.screen.y+p.baseScreen.y)/2;if(p.screen.x>15&&p.screen.x<innerWidth-15&&y>15&&y<innerHeight-65&&document.elementFromPoint(p.screen.x,y)===canvas)return{id:s.id,x:p.screen.x,y}}return null},key);
 if(!report.checks.clickTarget)fail('没有可点击的非当前图钉');
 else{const clickTarget=report.checks.clickTarget;await page.mouse.click(clickTarget.x,clickTarget.y);await wait(page,({k,id})=>window[k].state().activeId===id,{k:key,id:clickTarget.id},15000).catch(()=>{});report.checks.clickSelected=await page.evaluate(k=>window[k].state().activeId,key);report.checks.from=before.activeId;if(report.checks.clickSelected!==clickTarget.id)fail('点击非当前图钉失败')}
 await page.screenshot({path:path.join(out,'collapsed-final.png')});await page.close();
 const snapshot={checks:report.checks,denied:[...report.denied],issues:[...report.issues],errors:[...report.errors]};
 await fs.writeFile(path.join(out,'post-controls-state.json'),JSON.stringify(snapshot,null,2));
 await fs.writeFile(path.join(out,'iframe-final.html'),'<!doctype html><meta charset="utf-8"><body style="margin:0"><iframe src="'+url+'" style="border:0;width:100%;height:760px"></iframe></body>');
 const f=await browser.newPage();await f.setViewport({width:1080,height:760,deviceScaleFactor:1});await watch(f,true);await f.goto(pathToFileURL(path.join(out,'iframe-final.html')).href,{waitUntil:'domcontentloaded',timeout:120000});
 const child=f.frames().find(x=>x.url()===url);if(!child)fail('iframe 不存在');else{
  await wait(child,k=>window[k]?.ready===true,key,120000);await child.click('#panel [data-tab="list"]');await child.click('#view-list .item');await wait(child,k=>window[k].state().activeId===window[k].stops[0].id,key);await wait(child,()=>document.querySelector('#ph-img')?.complete&&document.querySelector('#ph-img').naturalWidth>=400);
  report.checks.iframe=await child.evaluate(k=>({station:window[k].state().activeId,canvasWidth:document.getElementById('gl').clientWidth,photo:document.querySelector('#ph-img').naturalWidth}),key);
  if(report.checks.iframe.canvasWidth<800||report.checks.iframe.photo<400)fail('iframe 失败');await child.evaluate(k=>window[k].setAnim(false),key);
 }
 await f.screenshot({path:path.join(out,'iframe-final.png')});await f.close();
 const m=await browser.newPage();await m.setViewport({width:390,height:844,deviceScaleFactor:1,isMobile:true,hasTouch:true});await watch(m,true);await m.goto(url,{waitUntil:'domcontentloaded',timeout:120000});await wait(m,k=>window[k]?.ready===true,key,120000);
 await m.tap('#panel [data-tab="list"]');await m.tap('#view-list .item');await wait(m,k=>window[k].state().activeId===window[k].stops[0].id,key);await wait(m,()=>document.querySelector('#ph-img')?.complete&&document.querySelector('#ph-img').naturalWidth>=400);
 report.checks.mobile=await m.evaluate(k=>({overflow:document.documentElement.scrollWidth>innerWidth,canvasWidth:document.getElementById('gl').clientWidth,photo:document.querySelector('#ph-img').naturalWidth,active:window[k].state().activeId,expected:window[k].stops[0].id,touch:navigator.maxTouchPoints}),key);
 if(report.checks.mobile.overflow||report.checks.mobile.photo<400||report.checks.mobile.touch<1)fail('移动端失败');await m.screenshot({path:path.join(out,'mobile-final.png')});await m.close();
 report.checks.noNetworkRequests=report.denied.length===0;report.pass=!report.issues.length&&!report.errors.length;
 await fs.writeFile(path.join(out,'verification-final.json'),JSON.stringify(report,null,2));
 if(!report.pass)throw Error('末段实测有失败项');
} catch(e){report.pass=false;report.errors.push(e.stack||e.message);fail(e.message)} finally {
 const previous=JSON.parse(await fs.readFile(path.join(out,'verification-summary.json'),'utf8'));const tour={};
 const stationPass=previous.stations===19&&previous.checks.offlineAllAssets===true&&previous.checks.autoProgress===true&&previous.checks.pause?.state?.paused===true&&previous.checks.pause?.state?.t===previous.checks.pause?.before?.t&&previous.checks.pause?.state?.phase===previous.checks.pause?.before?.phase&&previous.checks.completeTour?.index===18&&previous.checks.completeTour?.paused===false;
 const merged={pass:!!report.pass&&stationPass&&previous.checks.completeTour?.phase==='done'&&!previous.checks.completeTour?.on&&!previous.errors.length&&!previous.issues.length&&!report.errors.length&&!report.issues.length,province:'jiangxi',stations:previous.stations,errors:[...previous.errors,...report.errors],issues:[...previous.issues,...report.issues],checks:{...previous.checks,...report.checks},basis:'当前HTML已完成的19站真实列表点击、自动推进/暂停/末站报告，加相邻真实图钉与末段浏览器回归',stationPass,previousReportDate:tour.date,stationEvidence:'当前版本已完成19站真实列表点击；旧report.json因超时截断，只把可完整读取的19站汇总与末站结果用于合并，未将损坏文件判为通过',completedAt:new Date().toISOString()};
 await fs.writeFile(path.join(out,'verification-final.json'),JSON.stringify(report,null,2));await fs.writeFile(path.join(out,'verification-summary.json'),JSON.stringify(merged,null,2));if(browser)await browser.close();console.log(JSON.stringify(merged,null,2));process.exitCode=merged.pass?0:1;
}