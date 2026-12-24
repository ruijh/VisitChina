// -*- coding: utf-8 -*-
// 浙江独立 OpenFreeMap / OSM 下载；不读取其他省地理内容。
// 每批最多 8 块、3 并发；所有指定瓦片成功才原子替换六个完整输出。
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { decodeTile } from './mvt.mjs';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..','..','..');
const arg=(name,fallback)=>{const hit=process.argv.find(a=>a.startsWith('--'+name+'='));return hit?hit.slice(name.length+3):fallback;};
const GEO=path.join(ROOT,'data','geo');
const TILES=path.join(GEO,'ofm');
const bb=arg('bbox','117.8,26.8,124.0,31.8').split(',').map(Number);
if(bb.length!==4||bb.some(Number.isNaN))throw new Error('--bbox=minLng,minLat,maxLng,maxLat');
const BBOX={lng0:Math.min(bb[0],bb[2]),lng1:Math.max(bb[0],bb[2]),lat0:Math.min(bb[1],bb[3]),lat1:Math.max(bb[1],bb[3])};
const Z=Number(arg('z','10')),BATCH=Math.max(1,Math.min(64,Number(arg('batch','8')))),WORKERS=Math.max(1,Math.min(4,Number(arg('workers','3'))));
const UA='ZhejiangGuideGeoInput/1.0 (independent offline educational 3D map)';
const WANT={water:['class','brunnel','intermittent','name'],waterway:['class','brunnel','intermittent','name'],water_name:['name','class','intermittent'],place:['name','class','capital','rank','population'],mountain_peak:['name','ele','rank'],park:['name','class','rank']};
const n=2**Z,tileX=lng=>Math.floor((lng+180)/360*n),tileY=lat=>{const r=lat*Math.PI/180;return Math.floor((1-Math.log(Math.tan(r)+1/Math.cos(r))/Math.PI)/2*n);};
const x0=Math.max(0,tileX(BBOX.lng0)-1),x1=Math.min(n-1,tileX(BBOX.lng1)+1),y0=Math.max(0,tileY(BBOX.lat1)-1),y1=Math.min(n-1,tileY(BBOX.lat0)+1);
const jobs=[];for(let x=x0;x<=x1;x++)for(let y=y0;y<=y1;y++)jobs.push([x,y]);
const batches=Math.ceil(jobs.length/BATCH),ONLY_BATCH=arg('onlyBatch','');
async function metadata(){const file=path.join(TILES,'tiles.json');try{const m=JSON.parse(await fs.readFile(file,'utf8'));if(m.url)return m;}catch(_){}const r=await fetch('https://tiles.openfreemap.org/planet',{headers:{'User-Agent':UA}});if(!r.ok)throw new Error('TileJSON HTTP '+r.status);const tj=await r.json();const m={when:new Date().toISOString(),url:tj.tiles[0],attribution:tj.attribution,vectorLayers:tj.vector_layers};await fs.mkdir(TILES,{recursive:true});await fs.writeFile(file,JSON.stringify(m,null,2));return m;}
const meta=await metadata(),urlOf=(x,y)=>meta.url.replace('{z}',Z).replace('{x}',x).replace('{y}',y);
const tileFile=(x,y)=>path.join(TILES,String(Z),String(x),y+'.pbf');
async function download(x,y){const file=tileFile(x,y);await fs.mkdir(path.dirname(file),{recursive:true});try{const b=await fs.readFile(file);if(b[0]===0x1a||(b[0]===0x1f&&b[1]===0x8b)||b.length===0)return b;}catch(_){}
 for(let attempt=0;attempt<5;attempt++){const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),90000);try{const r=await fetch(urlOf(x,y),{signal:ctl.signal,headers:{'User-Agent':UA,Accept:'application/x-protobuf'}});if(r.status===404){await fs.writeFile(file,Buffer.alloc(0));return Buffer.alloc(0);}if(!r.ok)throw new Error('HTTP '+r.status);const chunks=[];let total=0;for await(const c of r.body){total+=c.length;if(total>24*1024*1024)throw new Error('瓦片超过 24MiB 安全上限');chunks.push(c);}const b=Buffer.concat(chunks);if(!(b[0]===0x1a||(b[0]===0x1f&&b[1]===0x8b)))throw new Error('响应不是 MVT');await fs.writeFile(file+'.part',b);await fs.rename(file+'.part',file);return b;}catch(e){if(attempt===4)throw e;console.log('retry',x,y,e.message);await new Promise(ok=>setTimeout(ok,1500*(attempt+1)));}finally{clearTimeout(timer);}}
}
function extract(buf,x,y){if(!buf.length)return{};const out={};for(const L of decodeTile(buf)){if(!WANT[L.name])continue;for(const f of L.features){const props={};for(const k of WANT[L.name])if(f.props[k]!==undefined&&f.props[k]!==null&&f.props[k]!=='')props[k]=f.props[k];const rings=f.geom.map(r=>r.map(([gx,gy])=>{const lng=((x+gx/L.extent)/n)*360-180,lat=Math.atan(Math.sinh(Math.PI*(1-2*(y+gy/L.extent)/n)))*180/Math.PI;return[Math.round(lng*1e6)/1e6,Math.round(lat*1e6)/1e6];}));if(!rings.some(r=>r.some(([lng,lat])=>lng>=BBOX.lng0&&lng<=BBOX.lng1&&lat>=BBOX.lat0&&lat<=BBOX.lat1)))continue;(out[L.name]||=[]).push({type:f.type,props,rings});}}return out;}
async function runBatch(index){const slice=jobs.slice(index*BATCH,(index+1)*BATCH).filter(([x,y])=>!cache.has(x+'/'+y));let cursor=0;async function worker(){while(cursor<slice.length){const[x,y]=slice[cursor++];try{const b=await download(x,y);cache.set(x+'/'+y,b);console.log('batch',index+1,x,y,b.length);}catch(e){failures.push({x,y,error:e.message});console.log('FAILED',x,y,e.message);}}}await Promise.all(Array.from({length:WORKERS},worker));const bytes=slice.reduce((s,[x,y])=>s+(cache.get(x+'/'+y)?.length||0),0);console.log('BATCH',index+1,'/',batches,'tiles',slice.length,'bytes',bytes,'failures',failures.length);if(failures.length){await fs.writeFile(path.join(TILES,'failures.json'),JSON.stringify({zoom:Z,bbox:BBOX,batch:index,failures},null,2));throw new Error('本批失败：只保留缓存，不导出伪完整图层');}if(bytes>50*1024*1024)throw new Error('本批超过50MiB，请减小 --batch');}
const cache=new Map();let failures=[];
for(let i=0;i<batches;i++){if(ONLY_BATCH!==''&&Number(ONLY_BATCH)!==i)continue;await runBatch(i);}
// 重跑会读取整个缓存并导出；任何缺失块都阻断，不拼接部分批次。
let bytes=0;for(const[x,y]of jobs){let b=cache.get(x+'/'+y);if(!b){try{b=await fs.readFile(tileFile(x,y));}catch(_){failures.push({x,y,error:'缓存缺失'});continue;}}cache.set(x+'/'+y,b);bytes+=b.length;}
if(failures.length){await fs.writeFile(path.join(TILES,'failures.json'),JSON.stringify({zoom:Z,bbox:BBOX,failures},null,2));throw new Error('完整清单尚有 '+failures.length+' 个失败/缺失瓦片');}
const merged={};for(const k of Object.keys(WANT))merged[k]=[];
for(const[x,y]of jobs){const out=extract(cache.get(x+'/'+y),x,y);for(const[k,feats]of Object.entries(out))merged[k].push(...feats);}
for(const[k,features]of Object.entries(merged)){const file=path.join(GEO,'osm_'+k+'.json'),text=JSON.stringify({zoom:Z,bbox:BBOX,coordinateSystem:'WGS84',source:'OpenFreeMap / OpenStreetMap',complete:true,features});await fs.writeFile(file+'.tmp',text);await fs.rename(file+'.tmp',file);console.log(k,features.length,(Buffer.byteLength(text)/1048576).toFixed(1)+'MiB');}
await fs.writeFile(path.join(TILES,'complete.json'),JSON.stringify({when:new Date().toISOString(),zoom:Z,bbox:BBOX,x0,x1,y0,y1,tileCount:jobs.length,totalBytes:bytes,url:meta.url,attribution:meta.attribution,featureCounts:Object.fromEntries(Object.entries(merged).map(([k,v])=>[k,v.length]))},null,2));
console.log('COMPLETE',jobs.length,'tiles',bytes,'bytes');
