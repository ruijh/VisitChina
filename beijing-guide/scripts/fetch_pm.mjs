import fs from 'node:fs/promises';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {PMTiles} from 'pmtiles';import Pbf from 'pbf';import {VectorTile} from '@mapbox/vector-tile';import {gunzipSync} from 'node:zlib';import crypto from 'node:crypto';
import fetch from 'node-fetch';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const url='https://btrfs.openfreemap.com/areas/planet/20261220_080001_pt/tiles.pmtiles';
class RangeSource{getKey(){return url;}async getBytes(offset,length,signal,etag){const response=await fetch(url,{headers:{Range:'bytes='+offset+'-'+(offset+length-1),'Accept-Encoding':'identity'},signal});if(response.status!==206)throw new Error('HTTP range '+response.status+' offset='+offset+' length='+length+' url='+url);const data=Buffer.from(await response.arrayBuffer());return{data:data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength),etag:response.headers.get('etag'),cacheControl:response.headers.get('cache-control'),expires:response.headers.get('expires')};}}
const p=new PMTiles(new RangeSource());console.log(await p.getHeader());
const B=[115.3,39.3,117.6,41.2];const xy=(lng,lat)=>[Math.floor((lng+180)/360*1024),Math.floor((1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*1024)];
const nw=xy(B[0],B[3]),se=xy(B[2],B[1]);const out=[];
for(let x=nw[0];x<=se[0];x++)for(let y=nw[1];y<=se[1];y++){
 const r=await p.getZxy(10,x,y);if(!r){out.push({z:10,x,y,error:'No official PMTiles tile entry'});continue;}
 let data=Buffer.from(r.data);if(data[0]===31&&data[1]===139)data=gunzipSync(data);
 const tile=new VectorTile(new Pbf(data));if(!Object.keys(tile.layers).length)throw Error('decoded no layers');
 const file=path.join(root,'data','geo','raw','ofm','10',String(x),y+'.pbf');await fs.mkdir(path.dirname(file),{recursive:true});await fs.writeFile(file,data);
 out.push({z:10,x,y,url,pm_tile:'10/'+x+'/'+y,file:path.relative(root,file).replaceAll('\\','/'),bytes:data.length,sha256:crypto.createHash('sha256').update(data).digest('hex'),layers:Object.keys(tile.layers)});
 console.log('saved',x,y,data.length);}
await fs.mkdir(path.join(root,'data','geo'),{recursive:true});await fs.writeFile(path.join(root,'data','geo','ofm-tiles.json'),JSON.stringify({zoom:10,x0:nw[0],x1:se[0],y0:nw[1],y1:se[1],bbox:B,source:'OpenFreeMap official PMTiles',complete:out.every(x=>!x.error),tiles:out},null,2));console.log('complete',out.length);

