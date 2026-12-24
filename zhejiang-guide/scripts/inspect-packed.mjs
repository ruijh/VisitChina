import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),"..");
const data=JSON.parse(fs.readFileSync(path.join(root,"build","data.json"),"utf8"));
const geoSources=JSON.parse(fs.readFileSync(path.join(root,"research","geo-sources.json"),"utf8"));
const report={province:path.basename(root),rawDem:{range:geoSources.dem.observedElevationRange,sourceLimitation:geoSources.dem.sourceLimitation,tileCount:geoSources.dem.tileCount},terrainJpegBytes:fs.statSync(path.join(root,"build","terrain.jpg")).size,normalJpegBytes:fs.statSync(path.join(root,"build","normal.jpg")).size,maskPngBytes:fs.statSync(path.join(root,"build","mask.png")).size,features:{prefectures:data.prefectures.length,cities:data.cities.length,rivers:data.rivers.length,lakes:data.lakes.length,peaks:data.peaks.length},limitations:["地形高程已限幅为不小于0；海面按OSM ocean几何设为0米","原始海域高程为测深数据，不将其当作山体起伏","钱塘江河口命名线不补画"]};
fs.writeFileSync(path.join(root,"research","terrain-source-audit.json"),JSON.stringify(report,null,2));
console.log(JSON.stringify(report));
