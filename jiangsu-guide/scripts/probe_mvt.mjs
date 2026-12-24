import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { VectorTile } from '@mapbox/vector-tile';
import { PbfReader as Pbf } from 'pbf';
import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const osm = path.join(ROOT, 'data', 'geo', 'osm');
const man = JSON.parse(fs.readFileSync(path.join(osm, 'tiles.json'), 'utf8'));
const TARGET = ['place','water','waterway','water_name','mountain_peak','park'];
const layerCounts = {}; const layerFields = {}; const tileHas = {}; let bytes = 0, errors = 0;
const samples = {};
for (const t of man.tiles) {
  if (!t.ok) continue;
  let buf = fs.readFileSync(path.join(ROOT, t.file));
  if (buf[0] === 0x1f && buf[1] === 0x8b) { try { buf = zlib.gunzipSync(buf); } catch(e) { errors++; continue; } }
  let vt; try { vt = new VectorTile(new Pbf(buf)); } catch(e) { errors++; continue; }
  bytes += buf.length;
  for (const [name, layer] of Object.entries(vt.layers)) {
    layerCounts[name] = (layerCounts[name] || 0) + layer.length;
    if (!layerFields[name]) layerFields[name] = new Set();
    if (TARGET.includes(name)) {
      tileHas[name] = (tileHas[name] || 0) + 1;
      for (let i = 0; i < Math.min(layer.length, 12); i++) {
        const f = layer.feature(i); const p = f.properties || {};
        for (const k of Object.keys(p)) layerFields[name].add(k);
        if (!samples[name]) samples[name] = [];
        if (samples[name].length < 6) samples[name].push({ type: f.type, extent: layer.extent, props: p, geom: f.loadGeometry().slice(0, 1).map(r => r.slice(0, 4)) });
      }
    }
  }
}
const out = { tileCount: man.okCount, decodedBytes: bytes, errors, layers: Object.fromEntries(Object.entries(layerCounts).sort((a,b)=>b[1]-a[1])), targetTilesPresent: tileHas, targetFields: Object.fromEntries(TARGET.map(k => [k, [...(layerFields[k] || [])]])), samples };
fs.writeFileSync(path.join(osm, 'layer-probe.json'), JSON.stringify(out, null, 2));
console.log('LAYERS', JSON.stringify(out.layers));
console.log('TARGET_TILES', JSON.stringify(tileHas));
console.log('FIELDS', JSON.stringify(out.targetFields));
for (const k of TARGET) console.log('SAMPLE', k, JSON.stringify(samples[k]?.slice(0,2) || []).slice(0, 700));
