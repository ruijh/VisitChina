import fs from 'node:fs';
import { chromium } from 'playwright';
import path from 'node:path';
process.chdir(path.resolve(import.meta.dirname,'..'));
const b=await chromium.launch({channel:'chrome',headless:true,args:['--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
await p.goto('file:///'+path.resolve('dist/shanghai-3d-guide.html').replace(/\\/g,'/')+'?i=9',{timeout:120000,waitUntil:'domcontentloaded'});await p.waitForFunction(()=>window.__guide&&document.querySelector('#loading.done'),null,{timeout:120000});
await p.evaluate(()=>window.__guide.setSidebar(false));await p.waitForFunction(()=>document.querySelector('#sidebar').getBoundingClientRect().width<=1&&document.querySelector('#gl').getBoundingClientRect().width>1438,null,{timeout:20000});
const pt=await p.evaluate(()=>{const g=window.__guide,a=g.state.list[9],p=g.map.project(a.id),cv=document.querySelector('#gl').getBoundingClientRect();return{x:cv.left+p.x,y:cv.top+p.y-16,id:a.id,label:g.map.pinById(a.id).el.getBoundingClientRect().toJSON()}});console.log('pt',pt);await p.mouse.click(pt.x,pt.y);await p.waitForTimeout(2000);console.log('click',await p.evaluate(()=>({selected:window.__guide.state.selected,sidebar:window.__guide.state.sidebarOpen,flight:window.__guide.info().flight})));
await p.screenshot({path:'shots/click-probe.png'});await b.close();