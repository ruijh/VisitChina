import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const read=p=>JSON.parse(fs.readFileSync(path.join(ROOT,p),'utf8'));
const b64=p=>'data:image/'+(p.endsWith('.png')?'png':'jpeg')+';base64,'+fs.readFileSync(path.join(ROOT,p)).toString('base64');
const stops=read('data/stations-20.json');
const geo=read('data/geo/continued/display-boundary.json');
const rivers=geoExtraneous();
function geoExtraneous(){return read('data/geo/continued/display-osm-elements.json')}
// 统一可读作者格式：剥离HTML标签、解码HTML实体、折叠空白，并去掉Commons推定作者提示前缀。
const decodeEntities=(s)=>s.replace(/&(#x[0-9a-f]+|#\d+|[a-z][a-z0-9]+);/gi,(m,e)=>{const k=e.toLowerCase();if(k[0]==='#'){const n=k[1]==='x'?parseInt(k.slice(2),16):parseInt(k.slice(1),10);return Number.isFinite(n)?String.fromCodePoint(n):m;}return ({amp:'&',lt:'<',gt:'>',quot:'"',apos:"'",nbsp:' '})[k]??m;});
const plainText=(s)=>decodeEntities(String(s??'').replace(/<[^>]*>/g,'')).replace(/\s+/g,' ').trim();
const plainAuthor=(s)=>plainText(s).replace(/No machine-readable author provided\.\s*/i,'').trim();
const photos={};
for(const s of stops){const m=s.photoMeta;const author=plainAuthor(m.artist);photos[s.id]={full:b64('data/photos/final/'+s.id+'.jpg'),thumb:b64('data/photos/final/'+s.id+'.thumb.jpg'),title:m.title,artist:author,license:m.license,licenseUrl:m.licenseUrl.replace(/^http:/,'https:'),pageUrl:m.pageUrl,caption:(s.id==='laoshan'?author+'（源页推定）':author)+' · '+m.license+' · '+s.name+(s.id==='laoshan'?'山地实景':'实景'),visualSubject:(s.id==='laoshan'?'崂山花岗岩山地实景':s.name+'画面与源页地点一致'),credit:m.credit,sha256:m.sha256,checked:{jpegDecoded:true,sourceMined:true,visualReview:'20张分体复核；旧28格联系表交叉核验'},licenceCaution:'许可与第三方权利非无限保证；携署名和许可条件再次分发前先读源页。'}}
const extra=read('data/geo/continued/display-osm-elements.json');
const landmarks=read('data/geo/continued/selected-osm-evidence.json');
const data={stops,geo:{bbox:geo.bbox,outline:geo.outline,cities:geo.cities,rivers:extra.rivers,riverLabels:extra.riverLabels,lakes:extra.lakes,peaks:extra.peaks},tex:{color:b64('data/tex/color.jpg'),height:b64('data/tex/height.png'),normal:b64('data/tex/normal.jpg')},photos,geoEvidence:{realOsmLayerNames:Object.keys(landmarks),boundary:'DataV山东GCJ-02派生WGS84；不使用邻省几何',tileSource:read('data/geo/ofm/tiles.json').url}};
fs.mkdirSync(path.join(ROOT,'build'),{recursive:true});
fs.writeFileSync(path.join(ROOT,'build/data-20.json'),JSON.stringify(data));
fs.writeFileSync(path.join(ROOT,'src/generated/data.js'),'// current 20-stop build; original material remains in research/data\nexport const DATA='+JSON.stringify(data)+';\n');
console.log('stops='+stops.length+' photos='+Object.keys(photos).length+' embeddedMB='+(fs.statSync(path.join(ROOT,'src/generated/data.js')).size/1048576).toFixed(2));
