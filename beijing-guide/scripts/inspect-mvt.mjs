import fs from 'node:fs';
import Pbf from 'pbf';
import { VectorTile } from '@mapbox/vector-tile';
const idx=JSON.parse(fs.readFileSync('data/geo/ofm-tiles.json','utf8'));
console.log('idx bbox',JSON.stringify(idx.bbox));
let allminx=1e9,allmaxx=-1e9,allminy=1e9,allmaxy=-1e9;
for(const t of idx.tiles){
 const raw=fs.readFileSync(t.file);const vt=new VectorTile(new Pbf(raw));
 for(const ln of ['place','water','waterway','mountain_peak','park','water_name']){
  const l=vt.layers[ln]; if(!l) continue;
  for(let i=0;i<l.length;i++){const f=l.feature(i);const g=f.toGeoJSON(t.x,t.y,t.z);const walk=c=>{if(typeof c[0]==='number'){allminx=Math.min(allminx,c[0]);allmaxx=Math.max(allmaxx,c[0]);allminy=Math.min(allminy,c[1]);allmaxy=Math.max(allmaxy,c[1]);}else c.forEach(walk)};walk(g.geometry.coordinates);}
 }
}
console.log('ALL layers bbox x',allminx.toFixed(3),allmaxx.toFixed(3),'y',allminy.toFixed(3),allmaxy.toFixed(3));
const t=idx.tiles[0];const vt=new VectorTile(new Pbf(fs.readFileSync(t.file)));
console.log('tile0',t.z,t.x,t.y,'layers',Object.keys(vt.layers));
for(const ln of ['place','water','waterway','mountain_peak','park','water_name']){const l=vt.layers[ln];if(!l){console.log(ln,'MISSING');continue;}let minx=1e9,maxx=-1e9,miny=1e9,maxy=-1e9,n=0,sample=null;for(let i=0;i<l.length;i++){const g=l.feature(i).toGeoJSON(t.x,t.y,t.z);const walk=c=>{if(typeof c[0]==='number'){minx=Math.min(minx,c[0]);maxx=Math.max(maxx,c[0]);miny=Math.min(miny,c[1]);maxy=Math.max(maxy,c[1]);n++}else c.forEach(walk)};walk(g.geometry.coordinates);if(!sample)sample={p:g.properties,type:g.geometry.type,c:JSON.stringify(g.geometry.coordinates).slice(0,120)};}console.log(ln,'features',l.length,'x',minx.toFixed(3),maxx.toFixed(3),'y',miny.toFixed(3),maxy.toFixed(3),'sample',JSON.stringify(sample).slice(0,300));}
const c=JSON.parse(fs.readFileSync('data/geo/osm-canonical.json','utf8'));console.log('canonical keys',Object.keys(c));console.log(JSON.stringify(c).slice(0,700));
