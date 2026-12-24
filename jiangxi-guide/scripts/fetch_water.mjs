// 从 OpenFreeMap（OSM 矢量瓦片，ODbL）提取指定范围内的水系与地名，输出 osm_<图层>.json 供各项目的构建脚本使用
// 默认范围是安徽；其它项目用参数指定，例如山东：
//   node tools/fetch_water.mjs --bbox=114.6,34.2,123.0,38.8 --dir=shandong-guide/data/geo --tiles=shandong-guide/data/geo/ofm
// 瓦片会缓存在 --tiles 目录里，重复运行只补缺失的。
//       node tools/fetch_water.mjs --inspect  只打印某块瓦片的图层概况
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { decodeTile } from './mvt.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
process.chdir(ROOT);
// 命令行参数：--bbox=minLng,minLat,maxLng,maxLat  --z=10  --dir=输出目录  --tiles=瓦片缓存目录
const arg = (name, fallback) => {
  const hit = process.argv.find((a) => a.startsWith('--' + name + '='));
  return hit ? hit.slice(name.length + 3) : fallback;
};
const GEO = path.resolve(ROOT, arg('dir', 'assets/geo'));
const TILES = path.resolve(ROOT, arg('tiles', path.join('assets', 'geo', 'ofm')));
const bb = arg('bbox', '114.6,29.2,119.9,34.9').split(',').map(Number);
if (bb.length !== 4 || bb.some(Number.isNaN)) throw new Error('--bbox 需要 4 个数字：minLng,minLat,maxLng,maxLat');
const BBOX = { lng0: Math.min(bb[0], bb[2]), lng1: Math.max(bb[0], bb[2]), lat0: Math.min(bb[1], bb[3]), lat1: Math.max(bb[1], bb[3]) };
const Z = Number(arg('z', '10'));
const ONLY = arg('layers', '').split(',').filter(Boolean);
const UA = 'Anhui3DTravelMap/1.0 (educational demo)';
const MAX_TILE = 24 * 1024 * 1024; // 单块瓦片体积上限，超出视为异常响应
// 需要的图层与要保留的字段（其余丢弃，减小体积）
const WANT = {
  water: ['class', 'brunnel', 'intermittent', 'name'],
  waterway: ['class', 'brunnel', 'intermittent', 'name'],
  water_name: ['name', 'class', 'intermittent'],
  place: ['name', 'class', 'capital', 'rank', 'population'],
  mountain_peak: ['name', 'ele', 'rank'],
  park: ['name', 'class', 'rank']
};
for (const k of Object.keys(WANT)) if (ONLY.length && !ONLY.includes(k)) delete WANT[k];

const n = 2 ** Z;
const tileX = (lng) => Math.floor(((lng + 180) / 360) * n);
const tileY = (lat) => {
  const r = (lat * Math.PI) / 180;
  return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * n);
};
// 瓦片局部坐标 -> 经纬度
function toLngLat(tx, ty, gx, gy, extent) {
  const wx = tx + gx / extent, wy = ty + gy / extent;
  const lng = (wx / n) * 360 - 180;
  const lat = (Math.atan(Math.sinh(Math.PI * (1 - (2 * wy) / n))) * 180) / Math.PI;
  return [lng, lat];
}

// ---------------------------------------------------------------- 下载
async function tileUrlTemplate() {
  const metaPath = path.join(TILES, 'tiles.json');
  try {
    const meta = JSON.parse(await fs.readFile(metaPath, 'utf8'));
    if (meta.url && Date.now() - Date.parse(meta.when) < 6 * 3600e3) return meta.url;
  } catch (_) { /* 重新获取 */ }
  const res = await fetch('https://tiles.openfreemap.org/planet', { headers: { 'User-Agent': UA } });
  if (!res.ok) throw new Error('TileJSON 获取失败 HTTP ' + res.status);
  const tj = await res.json();
  const url = tj.tiles[0];
  await fs.mkdir(TILES, { recursive: true });
  await fs.writeFile(metaPath, JSON.stringify({ when: new Date().toISOString(), url, attribution: tj.attribution }, null, 2));
  return url;
}

async function download(url, file) {
  try { const b = await fs.readFile(file); return b.length ? b : null; } catch (_) { /* 未缓存 */ }
  for (let i = 0; i < 5; i++) {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), 90000);
    try {
      const r = await fetch(url, { signal: ctl.signal, headers: { 'User-Agent': UA, Accept: 'application/x-protobuf' } });
      if (r.status === 404) { await fs.writeFile(file, Buffer.alloc(0)); return null; }
      if (!r.ok) throw new Error('HTTP ' + r.status);
      // 流式读取并限制体积：不把无上限的响应体整块读进内存
      const chunks = [];
      let total = 0;
      for await (const c of r.body) {
        total += c.length;
        if (total > MAX_TILE) throw new Error('瓦片体积异常');
        chunks.push(c);
      }
      const b = Buffer.concat(chunks);
      if (b[0] !== 0x1a) throw new Error('响应不是矢量瓦片');
      await fs.writeFile(file, b);
      return b;
    } catch (e) {
      if (i === 4) throw e;
      console.log('  重试', path.relative(TILES, file), e.message);
      await new Promise((ok) => setTimeout(ok, 1200 * (i + 1)));
    } finally {
      clearTimeout(timer);
    }
  }
  return null;
}

// ---------------------------------------------------------------- 提取
const x0 = tileX(BBOX.lng0) - 1, x1 = tileX(BBOX.lng1) + 1;
const y0 = tileY(BBOX.lat1) - 1, y1 = tileY(BBOX.lat0) + 1;
const tpl = await tileUrlTemplate();
const inBBox = ([lng, lat]) => lng >= BBOX.lng0 && lng <= BBOX.lng1 && lat >= BBOX.lat0 && lat <= BBOX.lat1;
const round = (v) => Math.round(v * 1e6) / 1e6;
const urlOf = (x, y) => tpl.replace('{z}', Z).replace('{x}', x).replace('{y}', y);

async function extract(x, y) {
  const file = path.join(TILES, String(Z), String(x), y + '.pbf');
  await fs.mkdir(path.dirname(file), { recursive: true });
  const buf = await download(urlOf(x, y), file);
  if (!buf || !buf.length) return null;
  const layers = decodeTile(buf);
  const out = {};
  for (const layer of layers) {
    if (!WANT[layer.name]) continue;
    const feats = [];
    for (const f of layer.features) {
      const props = {};
      for (const k of WANT[layer.name]) if (f.props[k] !== undefined && f.props[k] !== null && f.props[k] !== '') props[k] = f.props[k];
      const rings = f.geom.map((r) => r.map(([gx, gy]) => toLngLat(x, y, gx, gy, layer.extent).map(round)));
      if (!rings.some((r) => r.some(inBBox))) continue;
      feats.push({ type: f.type, props, rings });
    }
    if (feats.length) out[layer.name] = feats;
  }
  return out;
}

// --inspect：打印单块瓦片概况
if (process.argv.includes('--inspect')) {
  const cx = Math.floor((BBOX.lng0 + BBOX.lng1) / 2), cy = Math.floor((BBOX.lat0 + BBOX.lat1) / 2);
  const tx = tileX(cx), ty = tileY(cy);
  const file = path.join(TILES, String(Z), String(tx), ty + '.pbf');
  await fs.mkdir(path.dirname(file), { recursive: true });
  const layers = decodeTile(await download(urlOf(tx, ty), file));
  for (const L of layers) {
    const types = {};
    for (const f of L.features) types[f.type] = (types[f.type] || 0) + 1;
    console.log(`layer ${L.name.padEnd(18)} extent=${L.extent} features=${L.features.length} types=${JSON.stringify(types)}`);
  }
  process.exit(0);
}

const jobs = [];
for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) jobs.push([x, y]);
console.log(`z${Z} 瓦片 x ${x0}-${x1}, y ${y0}-${y1}，共 ${jobs.length} 块`);

const merged = {};
let done = 0, failed = 0;
let cursor = 0;
async function worker() {
  while (cursor < jobs.length) {
    const [x, y] = jobs[cursor++];
    try {
      const r = await extract(x, y);
      if (r) for (const [k, feats] of Object.entries(r)) (merged[k] ||= []).push(...feats);
    } catch (e) {
      failed++;
      console.log('瓦片失败', x, y, e.message);
    }
    done++;
    if (done % 50 === 0) console.log(`  ${done}/${jobs.length}`);
  }
}
await Promise.all(Array.from({ length: 8 }, worker));

for (const [k, feats] of Object.entries(merged)) {
  const out = path.join(GEO, `osm_${k}.json`);
  const text = JSON.stringify({ zoom: Z, bbox: BBOX, features: feats });
  await fs.writeFile(out, text);
  console.log(`${k}: ${feats.length} 个要素 -> ${path.relative(ROOT, out)} ${(Buffer.byteLength(text) / 1048576).toFixed(1)} MB`);
}
console.log('失败瓦片', failed);
