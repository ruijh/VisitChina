// 补充抓取：黄浦江水面（多组查询）、高速公路与内环快速路
import fs from 'node:fs';
import path from 'node:path';
const EP = 'https://maps.mail.ru/osm/tools/overpass/api/interpreter';
const OUT = path.resolve('raw');
const queries = {
  huangpu_way: '[out:json][timeout:120];way["natural"="water"]["name"~"黄浦江"](30.90,121.20,31.60,122.00);out geom;',
  huangpu_rel: '[out:json][timeout:120];relation["natural"="water"]["name"~"黄浦江"](30.90,121.20,31.60,122.00);out geom;',
  river_line: '[out:json][timeout:120];way["waterway"="river"]["name"~"黄浦江"](30.90,121.20,31.60,122.00);out geom;',
  motorway: '[out:json][timeout:150];way["highway"="motorway"](30.60,120.80,31.90,122.30);out geom;',
  trunk_core: '[out:json][timeout:150];way["highway"="trunk"](31.05,121.25,31.42,121.72);out geom;'
};
const only = process.argv.slice(2);
for (const [name, q] of Object.entries(queries)) {
  if (only.length && !only.includes(name)) continue;
  const file = path.join(OUT, `osm_${name}.json`);
  for (let attempt = 1; attempt <= 2; attempt++) {
    try {
      const res = await fetch(EP, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'User-Agent': 'MCodeMap/1.0' }, body: new URLSearchParams({ data: q }) });
      const text = await res.text();
      if (!res.ok || text.trim().startsWith('<')) throw new Error('bad ' + res.status + ' ' + text.slice(0, 80));
      const j = JSON.parse(text);
      fs.writeFileSync(file, JSON.stringify(j));
      let pts = 0, minLat = 99, maxLat = -99, minLon = 999, maxLon = -999;
      const acc = (g) => { for (const p of g || []) { pts++; minLat = Math.min(minLat, p.lat); maxLat = Math.max(maxLat, p.lat); minLon = Math.min(minLon, p.lon); maxLon = Math.max(maxLon, p.lon); } };
      for (const e of j.elements) { acc(e.geometry); for (const m of e.members || []) acc(m.geometry); }
      console.log(name, 'elements', j.elements.length, 'pts', pts, 'bbox', minLat.toFixed(3), minLon.toFixed(3), maxLat.toFixed(3), maxLon.toFixed(3), 'bytes', fs.statSync(file).size);
      break;
    } catch (e) { console.log(name, 'attempt', attempt, 'failed', e.message); await new Promise((r) => setTimeout(r, 3000)); }
  }
}
