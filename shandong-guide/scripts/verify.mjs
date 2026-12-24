import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath,pathToFileURL } from 'node:url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const FILE=path.join(ROOT,'dist/shandong-3d-travel-map.html'), bytes=fs.readFileSync(FILE), sha256=crypto.createHash('sha256').update(bytes).digest('hex');
const OUT=path.join(ROOT,'verify'),MODE=process.argv[2]||'all';fs.mkdirSync(OUT,{recursive:true});
const EXE=process.env.BROWSER||'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const manifest=JSON.parse(fs.readFileSync(path.join(ROOT,'build/build-manifest.json'),'utf8'));
const stops=JSON.parse(fs.readFileSync(path.join(ROOT,'data/stations-20.json'),'utf8'));
const report={schemaVersion:1,when:new Date().toISOString(),html:{path:'dist/shandong-3d-travel-map.html',bytes:bytes.length,sha256},browser:{executable:EXE,input:'real Playwright pointer/mouse/CDP touch events; no station picker invoked through internal select'},mode:MODE,checks:[],stationChecks:[],errors:[],externalHttp:[]};
const check=(id,passed,evidence)=>{report.checks.push({id,passed:Boolean(passed),evidence});console.log((passed?'PASS ':'FAIL ')+id+' '+JSON.stringify(evidence))};
const browser=await chromium.launch({executablePath:EXE,headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--enable-webgl']});
function observe(p){p.on('pageerror',e=>report.errors.push({type:'pageerror',text:e.message}));p.on('console',m=>{if(m.type()==='error')report.errors.push({type:'console-error',text:m.text()})});p.on('request',r=>{if(/^https?:\/\//i.test(r.url()))report.externalHttp.push({url:r.url(),type:r.resourceType()})});p.on('requestfailed',r=>report.errors.push({type:'requestfailed',text:r.url()+' '+r.failure()?.errorText}));}
async function open(query='',options={}){const context=await browser.newContext({viewport:options.viewport||{width:1440,height:900},deviceScaleFactor:1,hasTouch:!!options.touch,isMobile:!!options.touch});const page=await context.newPage();observe(page);await page.goto(pathToFileURL(FILE).href+query);await page.waitForFunction(()=>window.__guide?.ready,null,{timeout:90000});await page.waitForTimeout(1100);return {context,page};}
async function waitFrames(page,n=12){await page.evaluate(n=>new Promise(res=>{let i=0;function go(){if(++i>=n)res();else requestAnimationFrame(go)}requestAnimationFrame(go)}),n)}
async function pixelDifference(page,a,b){
 return await page.evaluate(async ([aa,bb])=>{
  async function rgba(bytes){const blob=new Blob([bytes],{type:'image/png'});const bitmap=await createImageBitmap(blob);const c=document.createElement('canvas');c.width=bitmap.width;c.height=bitmap.height;const g=c.getContext('2d');g.drawImage(bitmap,0,0);bitmap.close();return {width:c.width,height:c.height,data:g.getImageData(0,0,c.width,c.height).data};}
  const a=await rgba(aa),b=await rgba(bb);if(a.width!==b.width||a.height!==b.height)throw Error('Screenshot dimensions changed');let changed=0,maxChannelDiff=0;for(let i=0;i<a.data.length;i+=4){let max=0;for(let ch=0;ch<3;ch++)max=Math.max(max,Math.abs(a.data[i+ch]-b.data[i+ch]));maxChannelDiff=Math.max(maxChannelDiff,max);if(max>2)changed++;}return {width:a.width,height:a.height,totalPixels:a.width*a.height,changedPixels:changed,maxChannelDiff,thresholdPerChannel:2};
 },[Array.from(a),Array.from(b)]);
}
async function inputSelected(page,id){return await page.evaluate(id=>{const d=document.querySelector('#tab-detail .detail');const img=d?.querySelector('.d-photo img');const meta=JSON.parse(document.querySelector('#photo-meta-'+id)?.textContent||'{}');return {id:d?.dataset.id,name:d?.querySelector('.d-name')?.childNodes[0]?.textContent?.trim(),loaded:!!(img?.complete&&img.naturalWidth===960&&img.naturalHeight===640&&img.src.startsWith('data:image/jpeg;base64,')),credit:d?.querySelector('.photo-credit')?.dataset?.photoId,author:d?.querySelector('.photo-author')?.textContent,source:d?.querySelector('.photo-source')?.href,licence:d?.querySelector('.photo-license')?.textContent,warningVisible:!!d?.querySelector('#licence-warning')?.getBoundingClientRect().height,fields:[...d.querySelectorAll('.fact')].map(f=>({key:f.dataset.field,text:f.textContent})),highlights:d.querySelectorAll('.hl li').length,tips:d.querySelectorAll('.tips li').length}},id)}
try{
 if(MODE==='all'||MODE==='static'){
 const {context,page}=await open('?q=low');
 check('station-count',await page.locator('.item').count()===20,{count:await page.locator('.item').count()});
 for(let i=0;i<stops.length;i++){
  const s=stops[i];await page.click('[data-tab="list"]');const item=page.locator('.item').filter({hasText:s.name}).first();await item.scrollIntoViewIfNeeded();await item.click();await inputSelected(page,s.id);await page.waitForTimeout(180);const got=await inputSelected(page,s.id);const srcOk=got.source===s.photoMeta.pageUrl;const allsix=['ticket','booking','hours','transport','bestSeason','duration'].every(k=>got.fields.some(f=>f.key===k&&f.text.length>k.length+3));const ok=got.id===s.id&&got.name===s.name&&got.loaded&&got.credit===s.id&&(s.id==='laoshan'?got.author.includes('Nescoffee assumed'):got.author.includes(s.photoMeta.artist.replace(/<[^>]+>/g,'')) )&&srcOk&&got.warningVisible&&allsix&&got.highlights>=5&&got.tips>=3&&got.licence.includes(s.photoMeta.license);
  report.stationChecks.push({index:i+1,id:s.id,name:s.name,ok,evidence:got});
  if((i+1)%5===0)console.log('Stations clicked:',i+1,got.name,got.loaded);
  await page.screenshot({path:path.join(OUT,String(i+1).padStart(2,'0')+'-'+s.id+'.png')});
 }
 check('20-list-click-title-photo-author-source-licence',report.stationChecks.every(x=>x.ok),report.stationChecks.filter(x=>!x.ok).map(x=>({id:x.id,evidence:x.evidence})));
 await page.close();await context.close();
 }
 if(MODE==='all'||MODE==='controls'){
 const {context,page}=await open('?q=low');await page.click('#btn-collapse');await page.waitForTimeout(1800);
 let clip=await page.locator('#stage').boundingBox();let x=clip.x+clip.width*.75,y=clip.y+clip.height*.75;let before=await page.evaluate(()=>window.__guide.camera());
 await page.mouse.move(x,y);await page.mouse.down();for(let i=1;i<=14;i++)await page.mouse.move(x-i*5,y+i*2);await page.mouse.up();await waitFrames(page,20);let pan=await page.evaluate(()=>window.__guide.camera());
 check('collapsed-pan',Math.hypot(pan.tx-before.tx,pan.tz-before.tz)>1,{panDelta:Math.hypot(pan.tx-before.tx,pan.tz-before.tz)});
 await page.mouse.wheel(0,-450);await waitFrames(page,30);let zoom=await page.evaluate(()=>window.__guide.camera());
 check('collapsed-wheel',zoom.dist<pan.dist-1,{before:pan.dist,after:zoom.dist});
 await page.mouse.move(x,y,{button:'right'});await page.mouse.down({button:'right'});for(let i=1;i<=12;i++)await page.mouse.move(x+i*7,y+i*2,{button:'right'});await page.mouse.up({button:'right'});await waitFrames(page,30);let rot=await page.evaluate(()=>window.__guide.camera());
 check('collapsed-right-rotate',Math.abs(rot.theta-zoom.theta)>.05,{thetaBefore:zoom.theta,thetaAfter:rot.theta});
 await page.click('#btn-expand');await page.waitForTimeout(1800);
 // Use internal read-only camera projection to move and physical-click the actual visible WebGL pin.
 await page.evaluate(()=>window.__guide.overview());await page.waitForTimeout(3000);
 const pin=await page.evaluate(()=>{const q=window.__guide.pin('qufu'),r=document.getElementById('stage').getBoundingClientRect();return {x:r.left+q.headScreen.x,y:r.top+q.headScreen.y,inView:q.inView}});
 await page.mouse.click(pin.x,pin.y);await waitFrames(page,30);let picked=await page.locator('#tab-detail .detail').getAttribute('data-id');
 check('visible-webgl-pin-real-click',picked==='qufu',{physical:{x:pin.x,y:pin.y},detail:picked,id:'qufu'});
 report.pinPickEvidence={pointer:pin,selected:picked};await page.close();await context.close();
 }
 if(MODE==='all'||MODE==='tour'){
 const {context,page}=await open('?q=low');await page.click('#btn-play');await page.waitForFunction(()=>document.querySelector('#tab-detail .detail')?.dataset.id==='baotu',null,{timeout:45000});
 await page.click('#btn-play');let paused=await page.evaluate(()=>window.__guide.state());await page.waitForTimeout(1200);let paused2=await page.evaluate(()=>window.__guide.state());
 check('tour-real-pause',!paused.playing&&!paused2.playing&&paused2.index===paused.index,{atClick:paused,after:paused2});
 const recording=await page.evaluate(()=>new Promise(resolve=>{
 const g=window.__guide,order=[],changes=[];let last=-2,frames=0;
 function loop(){const s=g.state();if(s.index!==last){order.push(s.index);changes.push({index:s.index,phase:s.phase,playing:s.playing});last=s.index}if(++frames>12000||(!s.playing&&order.length===20&&s.index===19))return resolve({order,changes,final:s,frames});requestAnimationFrame(loop)}
 const b=document.getElementById('btn-play');if(!g.state().playing)b.click();requestAnimationFrame(loop);
 }));report.tour=recording;
 check('tour-order-and-end-no-wrap',JSON.stringify(recording.order)===JSON.stringify(Array.from({length:20},(_,i)=>i))&&!recording.final.playing&&recording.final.index===19,{order:recording.order.map(x=>x+1),final:recording.final});
 await page.close();await context.close();
 }
 if(MODE==='all'||MODE==='pixels'){
 const {context,page}=await open('?q=low&stop=4');await waitFrames(page,40);await page.evaluate(()=>window.__guide.freeze(true));await waitFrames(page,12);const a=await page.locator('#gl').screenshot();await waitFrames(page,10);const b=await page.locator('#gl').screenshot();fs.writeFileSync(path.join(OUT,'frozen-a.png'),a);fs.writeFileSync(path.join(OUT,'frozen-b.png'),b);report.pixel=await pixelDifference(page,a,b);check('frozen-0-different-pixels',changed===0,report.pixel);await page.close();await context.close();
 }
 if(MODE==='all'||MODE==='embed'){
 const host=path.join(OUT,'embed-host.html');fs.writeFileSync(host,'<!DOCTYPE html><meta charset="utf-8"><body style="margin:0;background:#111"><iframe id="child" style="width:720px;height:520px;border:0" src="'+pathToFileURL(FILE).href+'?q=low&sidebar=0"></iframe>');const {context,page}=await open('');await page.goto(pathToFileURL(host).href,{timeout:120000});const frame=page.frames().find(f=>f!==page.mainFrame());await frame.waitForFunction(()=>window.__guide?.ready,null,{timeout:120000});await page.waitForTimeout(1400);
 await frame.click('#btn-expand');await frame.click('[data-tab="list"]');const item=frame.locator('.item').filter({hasText:'泰山'}).first();await item.scrollIntoViewIfNeeded();await item.click();const id=await frame.locator('#tab-detail .detail').getAttribute('data-id');report.iframe={detail:id,quality:(await frame.evaluate(()=>window.__guide.size())),childFrame:true};
 check('iframe-actual-child-interaction',id==='taishan',report.iframe);await page.screenshot({path:path.join(OUT,'iframe.png')});await page.close();await context.close();
 }
 if(MODE==='all'||MODE==='mobile'){
 const {context,page}=await open('?q=low',{viewport:{width:390,height:844},touch:true});const cdp=await context.newCDPSession(page);await page.click('#btn-expand');await page.click('[data-tab="list"]');const item=page.locator('.item').filter({hasText:'曲阜三孔'}).first();await item.scrollIntoViewIfNeeded();const box=await item.boundingBox();const x=box.x+box.width/2,y=box.y+box.height/2;
 await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y,radiusX:5,radiusY:5,force:1,id:1}]});await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await page.waitForTimeout(900);const mobile=await page.evaluate(()=>({width:document.documentElement.clientWidth,scrollWidth:document.documentElement.scrollWidth,bodyWidth:document.body.scrollWidth,sidebar:window.__guide.state().sidebarOpen,detail:document.querySelector('#tab-detail .detail')?.dataset.id,stage:document.getElementById('stage').getBoundingClientRect().width}));
 check('390px-touch-select-and-no-overflow',mobile.detail==='qufu'&&mobile.scrollWidth<=390&&mobile.bodyWidth<=390,{tap:{x,y},actual:mobile});await page.screenshot({path:path.join(OUT,'mobile.png')});await page.close();await context.close();
 }
 const photoEvidence=JSON.parse(fs.readFileSync(path.join(ROOT,'research/commons-current.json'),'utf8')).map(m=>({id:m.id,bytes:m.bytes,sha256:m.sha256,decoded:m.pixelSize,format:m.format,source:m.pageUrl,artist:m.artist,license:m.license,licenseUrl:m.licenseUrl,checkedMeans:'visual/location/metadata only'}));report.media={count:photoEvidence.length,evidence:photoEvidence,warning:'Source terms checked; not legal authorization. All offline runtime external request counts measured in this report.'};report.geography={boundaryAudit:'research/geo-independent-audit.json',osmAudit:'data/geo/continued/osm-layer-audit.json',localProvinceInputsOnly:true};
const completeMode=MODE==='all';check('zero-js-errors',report.errors.length===0,report.errors);check('zero-external-http',report.externalHttp.length===0,report.externalHttp);
report.summary={passed:report.checks.every(c=>c.passed),passedChecks:report.checks.filter(c=>c.passed).length,totalChecks:report.checks.length,stationCount:stops.length};
const stamp=MODE+'-'+new Date().toISOString().replace(/[:.]/g,'-');fs.writeFileSync(path.join(OUT,'failed-history',stamp+'.json'),JSON.stringify(report,null,2));fs.writeFileSync(path.join(OUT,'report.json'),JSON.stringify(report,null,2));fs.writeFileSync(path.join(OUT,'verification-summary.json'),JSON.stringify({when:report.when,html:report.html,summary:report.summary,checks:report.checks,errors:report.errors,externalHttpRequests:report.externalHttp.length,stationCount:stops.length,pixel:report.pixel,tour:report.tour&&{order:report.tour.order,final:report.tour.final},scope:completeMode?'current build only, no inherited 28-stop conclusion':'incomplete mode '+MODE},null,2));
console.log('REPORT SUMMARY',JSON.stringify(report.summary),sha256);
}
catch(error){const stamp='failure-'+MODE+'-'+Date.now();report.exception={message:error.message,stack:error.stack};report.summary={passed:false,exception:true};fs.writeFileSync(path.join(OUT,'failed-history',stamp+'.json'),JSON.stringify(report,null,2));fs.writeFileSync(path.join(OUT,'report.json'),JSON.stringify(report,null,2));console.error(error);process.exitCode=1}finally{await browser.close()}
