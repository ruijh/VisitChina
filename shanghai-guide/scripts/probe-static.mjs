// 精准复核：侧栏过渡后的宽度、真实静止画面的差分像素位置
import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
import sharp from 'sharp';
const root=path.resolve(import.meta.dirname,'..'); process.chdir(root);
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
await page.goto('file:///'+root.replace(/\\/g,'/')+'/dist/shanghai-3d-guide.html', {timeout:90000, waitUntil:'domcontentloaded'});
await page.waitForFunction(() => window.__guide && document.querySelector('#loading.done'), null, { timeout: 90000 });
await page.evaluate(() => window.__guide.goto(8));
await page.waitForFunction(() => !window.__guide.info().flight, null, {timeout:120000});
await page.click('#sb-toggle');
for (let k=0;k<8;k++){await page.waitForTimeout(700); console.log('side',await page.evaluate(()=>({time:performance.now(),cls:document.querySelector('#app').className,open:window.__guide.state.sidebarOpen,side:document.querySelector('#sidebar').getBoundingClientRect().width,computed:getComputedStyle(document.querySelector('#sidebar')).width,canvas:document.querySelector('#gl').getBoundingClientRect().width,wrap:document.querySelector('#map-wrap').getBoundingClientRect().width,transitions:getComputedStyle(document.querySelector('#sidebar')).transition,gettext:document.querySelector('#sb-toggle').textContent})));}
await page.evaluate(() => { const g = window.__guide; g.pause();g.goto(23);});
await page.waitForFunction(() => !window.__guide.info().flight, null, {timeout:120000});
await page.waitForFunction(() => window.__guide.tour.phase==='dwell',null,{timeout:120000});
await page.evaluate(() => { const g=window.__guide;g.pause();g.map.controls.autoRotate=false;});
await page.waitForTimeout(500);
await page.screenshot({path:'shots/probe_static_a.png'});
await page.waitForTimeout(180);
await page.screenshot({path:'shots/probe_static_b.png'});
await page.evaluate(() => window.__guide.map.setActive(null));
await page.waitForFunction(() => Math.max(...window.__guide.info().pins.map(p=>p.glow))<0.001,null,{timeout:60000});
await page.waitForTimeout(600);
await page.screenshot({path:'shots/probe_quiet_a.png'});
await page.waitForTimeout(250);
await page.screenshot({path:'shots/probe_quiet_b.png'});
async function diff(a,b,name){const A=await sharp(a).raw().toBuffer({resolveWithObject:true});const B=await sharp(b).raw().toBuffer();let max=0;const coords=[];let n=0;const out=Buffer.alloc(A.data.length);for(let i=0;i<A.data.length;i+=3){const d=Math.max(Math.abs(A.data[i]-B[i]),Math.abs(A.data[i+1]-B[i+1]),Math.abs(A.data[i+2]-B[i+2]));out[i]=out[i+1]=out[i+2]=Math.min(255,d*4);if(d>10){n++;if(coords.length<50)coords.push([((i/3)%A.info.width),Math.floor((i/3)/A.info.width),d]);}if(d>max)max=d;}await sharp(out,{raw:{width:A.info.width,height:A.info.height,channels:3}}).png().toFile('shots/'+name+'.png');return {pixels:n,max,coords,frames:await page.evaluate(()=>({auto:window.__guide.map.controls.autoRotate,phase:window.__guide.tour.phase,count:window.__guide.info().pins.map(p=>p.glow).reduce((a,b)=>Math.max(a,b),0),az:window.__guide.map.controls.getAzimuthalAngle(),pol:window.__guide.map.controls.getPolarAngle(),pos:window.__guide.map.camera.position.toArray()}))};}
console.log('static diff',JSON.stringify(await diff('shots/probe_static_a.png','shots/probe_static_b.png','diff_static')));
console.log('quiet diff',JSON.stringify(await diff('shots/probe_quiet_a.png','shots/probe_quiet_b.png','diff_quiet')));
fs.writeFileSync('shots/probe-result.json',JSON.stringify({ok:true},null,1));
await browser.close();