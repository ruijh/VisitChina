import fs from "node:fs";
const root=new URL("../",import.meta.url);
const data=JSON.parse(fs.readFileSync(new URL("build/data.json",root),"utf8"));
const report={province:data.province,rawDem:data.dem.rawHeights.length,demRange:[Math.min(...data.dem.rawHeights),Math.max(...data.dem.rawHeights)],fieldClampedAtZero:data.dem.rawHeights.filter(v=>v<0).length,dtmSource:data.sources.dem,terrainJpegBytes:Buffer.from(data.terrainJpeg,"base64").length,normalPngBytes:Buffer.from(data.normalPng,"base64").length,stateMask:data.mask.length,features:Object.fromEntries(Object.entries(data.geo).filter(([k,v])=>Array.isArray(v)).map(([k,v])=>[k,v.length])),terrainPreparedForSingleFile:true};
fs.writeFileSync(new URL("research/terrain-source-audit.json",root),JSON.stringify(report,null,2));
console.log(JSON.stringify({...report,terrainJpegBytes:undefined,normalPngBytes:undefined}));
