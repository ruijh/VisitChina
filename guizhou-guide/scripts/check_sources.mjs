import fs from 'fs';
const ROOT='E:/3D地图/guizhou-guide';
const data=JSON.parse(fs.readFileSync(ROOT+'/data/attractions.json','utf8'));
const map=new Map();
for(const s of data.attractions){for(const x of s.sources){if(!map.has(x.url)) map.set(x.url,[]); map.get(x.url).push(s.id);}}
const jobs=[...map.entries()].map(([url,stations])=>({url,stations}));
async function check(j){const t0=Date.now(); try{const res=await fetch(j.url,{headers:{'user-agent':'Mozilla/5.0 (compatible; guizhou-guide-linkcheck/1.0)','accept':'*/*'},redirect:'follow',signal:AbortSignal.timeout(20000)}); const st=res.status; try{await res.body?.cancel();}catch{} return {...j,status:st,ok:st>=200&&st<400,blocked:[401,403,429].includes(st),finalUrl:res.url,ms:Date.now()-t0};}catch(e){return {...j,ok:false,error:String(e.message||e).slice(0,160),ms:Date.now()-t0};}}
const out=[]; let idx=0;
async function worker(){while(idx<jobs.length){const j=jobs[idx++]; out.push(await check(j));}}
await Promise.all(Array.from({length:6},()=>worker()));
out.sort((a,b)=>a.url.localeCompare(b.url));
const summary={total:out.length,ok:out.filter(x=>x.ok).length,blocked:out.filter(x=>x.blocked).length,failed:out.filter(x=>!x.ok&&!x.blocked).length};
fs.writeFileSync(ROOT+'/research/source_link_check.json',JSON.stringify({checkedAt:new Date().toISOString(),summary,links:out},null,1));
console.log(JSON.stringify(summary));
for(const x of out.filter(x=>!x.ok)) console.log('NONOK',x.status||'',x.error||'',x.url.slice(0,120),x.stations.join(','));
