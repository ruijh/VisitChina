// Decode OpenFreeMap z10 MVT tiles: expand tile-local integer coords using real z/x/y/extent to WGS84.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { VectorTile } from '@mapbox/vector-tile';
import { PbfReader as Pbf } from 'pbf';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OSM = path.join(ROOT, 'data', 'geo', 'osm');
const OUT = path.join(OSM, 'decoded'); fs.mkdirSync(OUT, { recursive: true });
const man = JSON.parse(fs.readFileSync(path.join(OSM, 'tiles.json'), 'utf8'));
const TARGET = ['place','water','waterway','water_name','mountain_peak','park'];
const writers = {}; const stats = {}; for (const l of TARGET) { writers[l] = fs.createWriteStream(path.join(OUT, l + '.ndjson')); stats[l] = { decoded: 0, point: 0, line: 0, polygon: 0, invalidGeom: 0 }; }
const tileStats = { decodedTiles: 0, gunzipTiles: 0, errors: 0, targetTilesPresent: Object.fromEntries(TARGET.map(k => [k, 0])) };
const DEG = 180 / Math.PI;
function ll(z, extent, tx, ty, p) {
  const n = extent * 2 ** z;
  const gx = tx * extent + p.x, gy = ty * extent + p.y;
  const lon = gx / n * 360 - 180;
  const lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * gy / n))) * DEG;
  return [Math.round(lon * 1e7) / 1e7, Math.round(lat * 1e7) / 1e7];
}
function ringArea(r) { let a = 0; for (let i = 0, j = r.length - 1; i < r.length; j = i++) a += r[j].x * r[i].y - r[i].x * r[j].y; return a / 2; }
function cleanRing(r) {
  const out = []; for (const p of r) { const q = ll(cur.t.z, cur.extent, cur.t.x, cur.t.y, p); if (!out.length || out[out.length-1][0] !== q[0] || out[out.length-1][1] !== q[1]) out.push(q); }
  if (out.length >= 2 && (out[0][0] !== out[out.length-1][0] || out[0][1] !== out[out.length-1][1])) out.push(out[0]);
  return out;
}
let cur = null;
for (const t of man.tiles) {
  if (!t.ok) continue;
  let buf = fs.readFileSync(path.join(ROOT, t.file));
  if (buf[0] === 0x1f && buf[1] === 0x8b) { buf = zlib.gunzipSync(buf); tileStats.gunzipTiles++; }
  let vt; try { vt = new VectorTile(new Pbf(buf)); } catch (e) { tileStats.errors++; continue; }
  tileStats.decodedTiles++;
  for (const layerName of TARGET) {
    const layer = vt.layers[layerName]; if (!layer) continue;
    tileStats.targetTilesPresent[layerName]++;
    for (let i = 0; i < layer.length; i++) {
      const f = layer.feature(i); const p = f.properties || {};
      cur = { t, extent: layer.extent };
      const rings = f.loadGeometry();
      let geometry = null;
      if (f.type === 1) {
        const pts = []; for (const r of rings) for (const q of r) pts.push(ll(t.z, layer.extent, t.x, t.y, q));
        if (pts.length === 1) geometry = { type: 'Point', coordinates: pts[0] };
        else if (pts.length > 1) geometry = { type: 'MultiPoint', coordinates: pts };
        stats[layerName].point++;
      } else if (f.type === 2) {
        const lines = rings.map(r => r.map(q => ll(t.z, layer.extent, t.x, t.y, q))).filter(l => l.length >= 2);
        if (lines.length === 1) geometry = { type: 'LineString', coordinates: lines[0] };
        else if (lines.length > 1) geometry = { type: 'MultiLineString', coordinates: lines };
        stats[layerName].line++;
      } else if (f.type === 3) {
        // MVT tile coords are y-down: clockwise (positive shoelace) = exterior ring
        const polys = []; let poly = null;
        for (const r of rings) {
          if (r.length < 3) continue;
          const a = ringArea(r);
          if (a > 0) { poly = [cleanRing(r)]; polys.push(poly); }
          else if (poly) { const h = cleanRing(r); if (a < 0 && h.length >= 4) poly.push(h); }
        }
        const good = polys.filter(poly => poly[0].length >= 4);
        if (good.length === 1) geometry = { type: 'Polygon', coordinates: good[0] };
        else if (good.length > 1) geometry = { type: 'MultiPolygon', coordinates: good };
        stats[layerName].polygon++;
      }
      if (!geometry) { stats[layerName].invalidGeom++; continue; }
      const props = {};
      for (const k of ['name','name:zh','name:zh-Hans','name:en','name_en','class','subclass','ele','rank','capital','id','intermittent','ele_ft']) if (p[k] !== undefined) props[k] = p[k];
      writers[layerName].write(JSON.stringify({ layer: layerName, tile: [t.z, t.x, t.y], extent: layer.extent, geomType: f.type, props, geometry }) + '\n');
      stats[layerName].decoded++;
    }
  }
}
await Promise.all(TARGET.map(l => new Promise(res => writers[l].end(res))));
const out = { generatedAt: new Date().toISOString(), method: 'MVT tile-local integer coords expanded with real z/x/y and layer.extent: lon=(tx*extent+px)/(extent*2^z)*360-180; lat=atan(sinh(pi*(1-2*(ty*extent+py)/(extent*2^z))))*180/pi', tiles: tileStats, layers: stats };
fs.writeFileSync(path.join(OSM, 'decode-summary.json'), JSON.stringify(out, null, 2));
console.log(JSON.stringify(out, null, 2));
