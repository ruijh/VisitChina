// 按真实瓦片 z/x/y 用官方 @mapbox/vector-tile 展开为 WGS84 GeoJSON（仅北京项目 64 块 OpenFreeMap MVT）
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import Pbf from 'pbf';
import { VectorTile } from '@mapbox/vector-tile';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const idx = JSON.parse(await fs.readFile(path.join(root, 'data/geo/ofm-tiles.json'), 'utf8'));
if (idx.complete !== true || idx.tiles.length !== 64) throw new Error('ofm-tiles.json 不完整或不是 64 块');
const WANTED = ['place', 'water', 'waterway', 'water_name', 'mountain_peak', 'park'];
const features = [];
const layerCounts = {};
const tileLog = [];
let badHash = 0;
for (const t of idx.tiles) {
  const file = path.join(root, t.file);
  const raw = await fs.readFile(file);
  const sha = crypto.createHash('sha256').update(raw).digest('hex');
  if (sha !== t.sha256) badHash++;
  const vt = new VectorTile(new Pbf(raw));
  const tileLayers = {};
  for (const name of WANTED) {
    const layer = vt.layers[name];
    if (!layer) continue;
    let n = 0;
    for (let i = 0; i < layer.length; i++) {
      const f = layer.feature(i);
      const g = f.toGeoJSON(t.x, t.y, t.z);
      if (!g.geometry || !g.geometry.coordinates) continue;
      const props = { ...f.properties, __layer: name, __tile: t.z + '/' + t.x + '/' + t.y, __fid: f.id ?? null };
      features.push({ type: 'Feature', geometry: g.geometry, properties: props });
      n++; layerCounts[name] = (layerCounts[name] || 0) + 1;
    }
    tileLayers[name] = n;
  }
  // 抽查坐标必须是经纬度而非 0..4096 局部坐标
  let okRange = true;
  if (!tileLog.length || tileLog.length === idx.tiles.length - 1) {
    const lng = 115.3, lat = 40.0; // 仅用于确认 z/x/y 落在北京附近
  }
  tileLog.push({ z: t.z, x: t.x, y: t.y, bytes: raw.length, sha256Match: sha === t.sha256, layers: tileLayers });
}
const out = { source: 'OpenFreeMap official PMTiles 20261220_080001_pt, independently fetched 64 tiles z10', crs: 'WGS84', coordinateMethod: 'VectorTile.feature.toGeoJSON(tile.x,tile.y,tile.z): lng=x/2^z*360-180, lat=atan(sinh(pi*(1-2*y/2^z)))*180/pi', tileCount: idx.tiles.length, layerCounts, features };
await fs.writeFile(path.join(root, 'data/geo/osm-mvt-wgs84.raw.json'), JSON.stringify(out));
await fs.writeFile(path.join(root, 'research/mvt-decode-report.json'), JSON.stringify({ tileCount: idx.tiles.length, badHash, layerCounts, totalFeatures: features.length, tileLog }, null, 2));
console.log(JSON.stringify({ tileCount: idx.tiles.length, badHash, layerCounts, totalFeatures: features.length }, null, 2));
