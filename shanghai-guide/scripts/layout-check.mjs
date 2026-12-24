import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
const root=path.resolve(import.meta.dirname,'..'); process.chdir(root);
const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const page=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
await page.goto('file:///'+root.replace(/\\/g,'/')+'/dist/shanghai-3d-guide.html',{timeout:90000,waitUntil:'domcontentloaded'});
await page.waitForFunction(()=>window.__guide&&document.querySelector('#loading.done'),null,{timeout:90000});
for(const side of [true,false]) {
  await page.evaluate(open=>window.__guide.setSidebar(open),side);
  const t=Date.now();
  await page.waitForFunction(open=>{const s=document.querySelector('#sidebar').getBoundingClientRect().width;const c=document.querySelector('#gl').getBoundingClientRect().width;return open?s>400&&s<=410&&Math.abs(c-1030)<2:s<=1&&c>1438;},side,{timeout:10000});
  console.log(JSON.stringify({open:side,ms:Date.now()-t}));
}
await browser.close()