// 从 Overpass 镜像拉取上海水系、地铁与主干道数据（OSM，ODbL）
import fs from 'node:fs';
import path from 'node:path';

const EP = 'https://maps.mail.ru/osm/tools/overpass/api/interpreter';
const OUT = path.resolve('raw');
fs.mkdirSync(OUT, { recursive: true });

const queries = {
  huangpu: '[out:json][timeout:120];(way["natural"="water"]["name"~"黄浦江"](30.95,121.25,31.60,122.00);relation["natural"="water"]["name"~"黄浦江"](30.95,121.25,31.60,122.00););out geom;',
  suzhou: '[out:json][timeout:60];way["waterway"~"river|canal"]["name"~"苏州河"](31.10,121.25,31.35,121.55);out geom;',
  lakes: '[out:json][timeout:60];(way["natural"="water"]["name"~"淀山湖|滴水湖|美兰湖|远香湖|金海湖"](30.90,120.90,31.60,122.10);relation["natural"="water"]["name"~"淀山湖"](30.90,120.90,31.60,122.10););out geom;',
  metro: '[out:json][timeout:180];relation["route"="subway"](30.70,120.90,31.50,122.00);out geom;',
  roads: '[out:json][timeout:180];way["highway"~"^(motorway|trunk)$"](30.60,120.80,31.90,122.30);out geom;',
  primary: '[out:json][timeout:180];way["highway"="primary"](31.15,121.35,31.32,121.62);out geom;'
};

const only = process.argv.slice(2);
for (const [name, q] of Object.entries(queries)) {
  if (only.length && !only.includes(name)) continue;
  const file = path.join(OUT, `osm_${name}.json`);
  if (fs.existsSync(file) && !only.length) { console.log(name, 'exists, skip'); continue; }
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const res = await fetch(EP, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'User-Agent': 'MCodeMap/1.0' }, body: new URLSearchParams({ data: q }) });
      const text = await res.text();
      if (!res.ok || text.trim().startsWith('<')) throw new Error('bad response ' + res.status + ' ' + text.slice(0, 120));
      const j = JSON.parse(text);
      fs.writeFileSync(file, JSON.stringify(j));
      console.log(name, 'ok elements=', j.elements.length, 'bytes=', fs.statSync(file).size);
      break;
    } catch (e) {
      console.log(name, 'attempt', attempt, 'failed:', e.message);
      await new Promise((r) => setTimeout(r, 4000));
    }
  }
}
