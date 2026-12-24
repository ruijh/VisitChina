import { chromium } from 'playwright';
import path from 'node:path';
import sharp from 'sharp';
import fs from 'node:fs';
const root=path.resolve(import.meta.dirname,'..');
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const page=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
await page.goto('file:///'+root.replace(/\\/g,'/')+'/dist/shanghai-3d-guide.html?i=23',{timeout:90000,waitUntil:'domcontentloaded'});
await page.waitForFunction(()=>window.__guide&&document.querySelector('#loading.done'),null,{timeout:90000});
console.log('loaded', await page.evaluate(()=>({i:window.__guide.info().selected,playing:window.__guide.tour.playing,flight:window.__guide.info().flight})));
await page.evaluate(()=>{const g=window.__guide;g.pause();g.map.controls.autoRotate=false;g.map.controls.enableDamping=false;g.map.update(1/60,0);g.map.controls.update(0);});
await page.evaluate(()=>window.__guide.map.setActive(null));
await page.waitForFunction(()=>Math.max(...window.__guide.info().pins.map(p=>p.glow))<0.001,null,{timeout:90000});
async function snap(file){await page.screenshot({path:file});}
await snap(root+'/shots/static_quiet1.png');
await page.waitForTimeout(200);
await snap(root+'/shots/static_quiet2.png');
const A=await sharp(root+'/shots/static_quiet1.png').raw().toBuffer({resolveWithObject:true});
const B=await sharp(root+'/shots/static_quiet2.png').raw().toBuffer();
let n=0,max=0;const coords=[];const diff=Buffer.alloc(A.data.length);
for(let i=0;i<A.data.length;i+=3){const d=Math.max(Math.abs(A.data[i]-B[i]),Math.abs(A.data[i+1]-B[i+1]),Math.abs(A.data[i+2]-B[i+2]));diff[i]=diff[i+1]=diff[i+2]=Math.min(255,d*3);if(d>10){n++;if(coords.length<50)coords.push([((i/3)%A.info.width),Math.floor((i/3)/A.info.width),d]);}max=Math.max(max,d);}
await sharp(diff,{raw:{width:A.info.width,height:A.info.height,channels:3}}).png().toFile(root+'/shots/static_diff.png');
console.log(JSON.stringify({changed:n,max,coords,az:await page.evaluate(()=>window.__guide.map.controls.getAzimuthalAngle())}));
await browser.close();