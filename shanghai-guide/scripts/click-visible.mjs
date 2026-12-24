// 补测：收起侧栏，完成平移缩放旋转后点击真实的当前可见图钉。
import { chromium } from 'playwright';
import fs from 'node:fs';import path from 'node:path';process.chdir(path.resolve(import.meta.dirname,'..'));
const b=await chromium.launch({channel:'chrome',headless:true,args:['--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
await p.goto('file:///'+path.resolve('dist/shanghai-3d-guide.html').replace(/\\/g,'/')+'?i=23',{waitUntil:'domcontentloaded',timeout:120000});await p.waitForFunction(()=>window.__guide&&document.querySelector('#loading.done'),null,{timeout:120000});await wait(2000);
await p.evaluate(()=>window.__guide.setSidebar(false));await p.waitForFunction(()=>document.querySelector('#gl').getBoundingClientRect().width>1438,null,{timeout:20000});
await p.mouse.move(600,420);await p.mouse.down();await p.mouse.move(500,380,{steps:6});await p.mouse.up();await p.waitForTimeout(300);await p.mouse.wheel(0,-500);await p.waitForTimeout(400);await p.mouse.down();await p.mouse.move(700,400,{steps:6});await p.mouse.up({button:'right'});await p.waitForTimeout(500);
const results=[];
for (const id of ['swfc','shanghai_tower']){
 const pt=await p.evaluate((id)=>{const g=window.__guide, pin=g.map.pinById(id),el=pin.el.getBoundingClientRect();g.map.update(0.01,performance.now()/1000);const x=el.left+el.width/2,y=el.top+el.height+16;return{id,x,y,label:el.toJSON(),visible:!!(el.width&&el.top>=0&&el.top<700),pick:g.map.pick(x,y)}},id);
 if(pt.visible&&pt.pick===id){await p.mouse.click(pt.x,pt.y);await p.waitForTimeout(2000);const res=await p.evaluate(()=>({selected:window.__guide.state.selected,sidebarOpen:window.__guide.state.sidebarOpen,active:window.__guide.map.state.activeId,card:document.querySelector('#tourcard').classList.contains('show')}));results.push({...pt,result:res,ok:res.selected===id&&res.active===id&&!res.sidebarOpen&&res.card});break;}
}
console.log(JSON.stringify(results,null,1));fs.writeFileSync('shots/click-final.json',JSON.stringify(results,null,1));await p.screenshot({path:'shots/click-final.png'});await browserClose(b);results.every(r=>r.ok)?null:process.exit(1);
async function wait(ms){return new Promise(r=>setTimeout(r,ms))};async function browserClose(b){await b.close()}