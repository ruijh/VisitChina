// Tianjin-only self-contained offline build, assets restricted to owned src_tianjin/build.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const src=path.join(root,'src_tianjin'),dir=path.join(root,'build'),out=path.join(root,'dist');
const data=JSON.parse(await fs.readFile(path.join(dir,'data.json'),'utf8'));
if(data.provinceName!=='天津市'||data.adcode!==120000||data.attractions.length!==20)throw new Error('Must contain exactly 20 independently researched Tianjin stops');
if(data.geographySources.dem.decodedCount!==16||data.geographySources.ofm.decodedCount!==42||!data.geographySources.ofm.complete)throw new Error('Unverified tile data cannot be published as valid');
for(const p of data.prefectures){if(!p.geometry||p.rings.some(r=>r.length<4||r[0][0]!==r.at(-1)[0]||r[0][1]!==r.at(-1)[1]))throw Error('Degenerate district '+p.name)}
if(data.province.some(r=>r.length<4)||!data.rivers.length||!data.peaks.length||!data.osmPlaces.length)throw Error('Incomplete geography');
const b64=async(f,mime)=>'data:'+mime+';base64,'+(await fs.readFile(f)).toString('base64');
data.assets={terrain:await b64(path.join(dir,'terrain.jpg'),'image/jpeg'),normal:await b64(path.join(dir,'normal.jpg'),'image/jpeg'),mask:await b64(path.join(dir,'mask.png'),'image/png')};
for(const a of data.attractions){
 if(!a.photo||!/^photos\/tianjin_\d+\.jpg$/.test(a.photo.file))throw Error('Unowned photo path '+a.id);
 a.photo.src=await b64(path.join(dir,'photos',path.basename(a.photo.file)),'image/jpeg');
 if(!a.photo.src)throw Error('empty data image '+a.id);
}
const compiled=await build({entryPoints:[path.join(src,'main.js')],bundle:true,format:'iife',minify:true,target:['es2020'],legalComments:'none',write:false});
const [html,css]=await Promise.all([fs.readFile(path.join(src,'index.template.html'),'utf8'),fs.readFile(path.join(src,'style.css'),'utf8')]);
const json=JSON.stringify(data).split('<\/').join('<\\/');
const output=html.replace('/*__CSS__*/',()=>css).replace('/*__DATA__*/',()=>json).replace('/*__APP__*/',()=>compiled.outputFiles[0].text);
if(/__(?:SICHUAN)/.test(output)||/四川|南充|重庆/.test(output))throw new Error('Reference-province contamination');
await fs.mkdir(out,{recursive:true});
const file=path.join(out,'tianjin-3d-travel-map.html');await fs.writeFile(file,output,'utf8');
console.log(JSON.stringify({file,bytes:Buffer.byteLength(output),stations:data.attractions.length,photos:20,offlineScript:'bundled',dem:16,openFreeMapValidation:data.geographySources.ofm.decodedCount}));
