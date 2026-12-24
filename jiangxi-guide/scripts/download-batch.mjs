//只在江西子目录内下载候选照片，遇到限流会退避
import fs from 'node:fs';import path from 'node:path';
process.chdir(path.resolve(import.meta.dirname,'..'));const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const all=JSON.parse(fs.readFileSync('photos/candidates.json','utf8'));const id=process.argv[2];if(id){for(const k of Object.keys(all))if(k!==id)delete all[k]}
const cands=Object.fromEntries(Object.entries(all).filter(([k,ls])=>ls.some((c,i)=>!fs.existsSync('photos/candidates/'+k+'_'+i+'.jpg'))));
for(const[id,ls]of Object.entries(cands))for(let i=0;i<ls.length;i++){
 const c=ls[i],file='photos/candidates/'+id+'_'+i+'.jpg';
 if(fs.existsSync(file)&&fs.statSync(file).size>5000)continue;
 const url=c.thumb.replace('thumb.wikimedia.org','upload.wikimedia.org');
 for(let k=0;k<2;k++){
  try{const r=await fetch(url,{headers:{'User-Agent':'Jiangxi3DGuide/1.0 (offline educational travel map)'},signal:AbortSignal.timeout(30000)});if(!r.ok)throw new Error('HTTP '+r.status);const buf=Buffer.from(await r.arrayBuffer());fs.writeFileSync(file,buf);console.log('OK',id,i);break;}catch(e){console.log('MISS',id,i,e.message);await sleep(30000)}
 }
 await sleep(2200)
}
console.log('batch done')