// 拉取安徽省界/地市边界 GeoJSON 与 Terrarium 高程瓦片
// 用法：node tools/fetch_geo.mjs
import fs from 'node:fs/promises';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname).replace(/^\/([A-Za-z]:)/, '$1'), '..');
const GEO = path.join(ROOT, 'assets', 'geo');
const DEM = path.join(ROOT, 'assets', 'dem');
const UA = 'Anhui3DTravelMap/1.0 (educational demo)';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function get(url, dest) {
  for (let i = 0; i < 4; i++) {
    try {
      const r = await fetch(url, { headers: { 'User-Agent': UA } });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const buf = Buffer.from(await r.arrayBuffer());
      await fs.writeFile(dest, buf);
      return buf.length;
    } catch (e) {
      if (i === 3) throw e;
      await sleep(1500 * (i + 1));
    }
  }
}

await fs.mkdir(GEO, { recursive: true });
await fs.mkdir(DEM, { recursive: true });

for (const [name, url] of [
  ['anhui_full.json', 'https://geo.datav.aliyun.com/areas_v3/bound/340000_full.json'],
  ['anhui_outline.json', 'https://geo.datav.aliyun.com/areas_v3/bound/340000.json']
]) {
  const n = await get(url, path.join(GEO, name));
  console.log(`${name}  ${n} bytes`);
}

// 安徽范围（含少量外扩）
const BBOX = { minLng: 114.6, maxLng: 119.9, minLat: 29.2, maxLat: 34.9 };
const Z = 8;
const n = 2 ** Z;
const xOf = (lng) => ((lng + 180) / 360) * n;
const yOf = (lat) => {
  const rad = (lat * Math.PI) / 180;
  return ((1 - Math.log(Math.tan(rad) + 1 / Math.cos(rad)) / Math.PI) / 2) * n;
};
const x0 = Math.floor(xOf(BBOX.minLng)), x1 = Math.floor(xOf(BBOX.maxLng));
const y0 = Math.floor(yOf(BBOX.maxLat)), y1 = Math.floor(yOf(BBOX.minLat));
const tiles = [];
for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) tiles.push({ x, y });
console.log(`zoom ${Z}  x ${x0}-${x1}  y ${y0}-${y1}  共 ${tiles.length} 块`);

const meta = { zoom: Z, x0, x1, y0, y1, bbox: BBOX, tiles: [] };
for (const t of tiles) {
  const url = `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${Z}/${t.x}/${t.y}.png`;
  const file = `${Z}_${t.x}_${t.y}.png`;
  const bytes = await get(url, path.join(DEM, file));
  meta.tiles.push({ ...t, file, bytes });
  await sleep(150);
}
await fs.writeFile(path.join(DEM, 'tiles.json'), JSON.stringify(meta, null, 2), 'utf8');
console.log('高程瓦片完成');
