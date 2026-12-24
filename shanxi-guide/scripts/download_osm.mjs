// Download and decode only Shanxi OpenFreeMap z10 tiles; fully resumable.
import fs from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import { gunzipSync } from 'node:zlib';
import { VectorTile } from '@mapbox/vector-tile';
import Pbf from 'pbf';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const OUT=path.join(ROOT,'data','geo','osm');
const [xmin,ymin,xmax,ymax]=JSON.parse(await fs.readFile(path.join(ROOT,'data','region.json'),'utf8')).bbox;
const z=10,xt=lon=>Math.floor((lon+180)/360*2**z),yt=lat=>Math.floor((1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*2**z);
const bounds={x0:xt(xmin),x1:xt(xmax),y0:yt(ymax),y1:yt(ymin)};
const catalog=await (await fetch('https://tiles.openfreemap.org/planet')).json();const base=catalog.tiles[0];
await fs.mkdir(OUT,{recursive:true});
const index={source:base,tilejson:'https://tiles.openfreemap.org/planet',attribution:catalog.attribution,z,...bounds,expected:(bounds.x1-bounds.x0+1)*(bounds.y1-bounds.y0+1),tiles:[]};
const features=Object.fromEntries(['place','water','waterway','water_name','mountain_peak','park','poi'].map(k=>[k,[]]));
function layerGeo(feature,extent){const coords=feature.loadGeometry();const e=extent;const rings=coords.map(r=>r.map(p=>[(feature.bbox?0:0)+(p.x/e*360-180),Math.atan(Math.sinh(Math.PI*(1-2*p.y/e)))*180/Math.PI]));return rings;}
async function one(x,y){
  const rel=path.join('z10',String(x),y+'.pbf'),dst=path.join(OUT,rel),url=base.replace('{z}',z).replace('{x}',x).replace('{y}',y);
  let b;if(existsSync(dst))b=await fs.readFile(dst);else{
    let r;for(let n=0;n<4;n++){try{r=await fetch(url,{headers:{'User-Agent':'ShanxiOfflineMap/1.0'}});if(r.ok)break;}catch{} }
    if(!r?.ok)throw new Error('HTTP '+r?.status+' '+url);
    const arr=new Uint8Array(await r.arrayBuffer());
    try{b=arr[0]===0x1f&&arr[1]===0x8b?gunzipSync(arr):arr;}catch{throw new Error('gzip decode '+url);}
    await fs.mkdir(path.dirname(dst),{recursive:true});await fs.writeFile(dst,b);
  }
  const tile=new VectorTile(new Pbf(b));const local={};
  for(const layerName of Object.keys(tile.layers)){
    if(!Object.hasOwn(features,layerName))continue;
    const layer=tile.layers[layerName];local[layerName]=0;
    for(let i=0;i<layer.length;i++){
      const f=layer.feature(i);let rings;
      if(f.type===1){rings=f.loadGeometry().map(ring=>ring.map(p=>[layerName==='poi'?(x+p.x/layer.extent)*360/2**z-180:(x+p.x/layer.extent)*360/2**z-180,Math.atan(Math.sinh(Math.PI*(1-2*(y*layer.extent+p.y)/(layer.extent*2**z))))*180/Math.PI]));}
      else {
        rings=f.loadGeometry().map(ring=>ring.map(p=>[(x+p.x/layer.extent)*360/2**z-180,Math.atan(Math.sinh(Math.PI*(1-2*(y*layer.extent+p.y)/(layer.extent*2**z))))*180/Math.PI]));
      }
      features[layerName].push({type:f.type,rings,props:f.properties,element_id:f.id,source_layer:layerName,source_tile:[z,x,y]});local[layerName]++;
    }
  }
  const record={z,x,y,file:rel.split(path.sep).join('/'),url,bytes:b.length,sha256:createHash('sha256').update(b).digest('hex'),decoded:true,layers:Object.fromEntries(Object.entries(tile.layers).map(([k,v])=>[k,v.length])),selectedCounts:local};
  console.log('z10',x,y,b.length,Object.keys(tile.layers).join(','));return record;
}
for(let y=bounds.y0;y<=bounds.y1;y++)for(let x=bounds.x0;x<=bounds.x1;x++)index.tiles.push(await one(x,y));
index.complete=index.tiles.length===index.expected;
await fs.writeFile(path.join(OUT,'tiles.json'),JSON.stringify(index,null,2));
for(const [name,rows]of Object.entries(features))await fs.writeFile(path.join(ROOT,'data','geo','osm_'+name+'.json'),JSON.stringify({source_release:base,features:rows}));
await fs.writeFile(path.join(ROOT,'research','osm-decode-validation.json'),JSON.stringify({zoom:10,bounds,source:base,count:index.tiles.length,expected:index.expected,complete:index.complete,featureCounts:Object.fromEntries(Object.entries(features).map(([k,v])=>[k,v.length]))},null,2));
console.log('OpenFreeMap complete:',index.complete,index.tiles.length);