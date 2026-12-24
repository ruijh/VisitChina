// Download and independently derive six Hunan OSM/OpenFreeMap input layers.
// Writes only data/geo/osm_*.json, data/geo/ofm cache, and geo-sources.json.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { decodeTile } from './fetch_osm_mvt.mjs';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const GEO = path.join(ROOT, 'data', 'geo');
const TILES = path.join(GEO, 'ofm');
const BBOX = { lng0: 108.35, lat0: 24.05, lng1: 114.75, lat1: 30.65 };
const Z = 10;
const UA = 'HunanGuideGeoInput/1.0 (offline educational map)';
const WANT = {
  place: ['name', 'class', 'capital', 'rank', 'population'],
  water: ['class', 'brunnel', 'intermittent', 'name'],
  waterway: ['class', 'brunnel', 'intermittent', 'name'],
  water_name: ['name', 'class', 'intermittent'],
  mountain_peak: ['name', 'ele', 'rank'],
  park: ['name', 'class', 'rank'],
};
const n = 2 ** Z;
const tileX = lng => Math.floor((lng + 180) / 360 * n);
function tileY(lat) {
  const r = lat * Math.PI / 180;
  return Math.floor((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * n);
}
const x0 = tileX(BBOX.lng0) - 1, x1 = tileX(BBOX.lng1) + 1;
const y0 = tileY(BBOX.lat1) - 1, y1 = tileY(BBOX.lat0) + 1;
const timestamp = () => new Date().toISOString();
const generatedAt = timestamp();
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
const round = v => Math.round(v * 1e6) / 1e6;
const inBbox = ([lng, lat]) => lng >= BBOX.lng0 && lng <= BBOX.lng1 && lat >= BBOX.lat0 && lat <= BBOX.lat1;
function point(tx, ty, gx, gy, extent) {
  const wx = tx + gx / extent, wy = ty + gy / extent;
  return [round(wx / n * 360 - 180), round(Math.atan(Math.sinh(Math.PI * (1 - 2 * wy / n))) * 180 / Math.PI)];
}
async function fetchBytes(url, timeout = 90000) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout);
  try {
    return await fetch(url, { signal: ctl.signal, headers: { 'User-Agent': UA, 'Accept-Encoding': 'identity' } });
  } finally { clearTimeout(timer); }
}
async function download(url, file) {
  try {
    const buf = await fs.readFile(file);
    if (!buf.length || buf[0] === 0x1a || (buf[0] === 0x1f && buf[1] === 0x8b)) return buf;
  } catch { /* not cached */ }
  let lastError;
  for (let attempt = 0; attempt < 5; attempt++) {
    try {
      const response = await fetchBytes(url);
      if (response.status === 404) {
        await fs.mkdir(path.dirname(file), { recursive: true });
        await fs.writeFile(file, Buffer.alloc(0));
        return null;
      }
      if (!response.ok) throw new Error('HTTP ' + response.status);
      const chunks = [];
      let length = 0;
      for await (const chunk of response.body) {
        length += chunk.length;
        if (length > 24 * 1024 * 1024) throw new Error('tile exceeds 24 MB');
        chunks.push(chunk);
      }
      const buf = Buffer.concat(chunks);
      if (buf[0] !== 0x1a && !(buf[0] === 0x1f && buf[1] === 0x8b)) throw new Error('response is not PBF');
      await fs.mkdir(path.dirname(file), { recursive: true });
      await fs.writeFile(file, buf);
      return buf;
    } catch (error) {
      lastError = error;
      await pause(1200 * (attempt + 1));
    }
  }
  throw lastError;
}

const metaResponse = await fetchBytes('https://tiles.openfreemap.org/planet');
if (!metaResponse.ok) throw new Error('OpenFreeMap TileJSON HTTP ' + metaResponse.status);
const tileMeta = await metaResponse.json();
const template = tileMeta.tiles[0];
await fs.mkdir(TILES, { recursive: true });
// The OSM cache metadata includes its own timestamp, mirror and request extent.
await fs.writeFile(path.join(TILES, 'tiles.json'), JSON.stringify({
  when: generatedAt, url: template, attribution: tileMeta.attribution,
  zoom: Z, bbox: BBOX, x0, x1, y0, y1,
}, null, 2));

const jobs = [];
for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) jobs.push([x, y]);
console.log('OSM z' + Z, 'tiles', jobs.length, 'x', x0 + '-' + x1, 'y', y0 + '-' + y1);
const merged = Object.fromEntries(Object.keys(WANT).map(k => [k, []]));
let cursor = 0, done = 0;
const failures = [];
async function worker() {
  while (cursor < jobs.length) {
    const [x, y] = jobs[cursor++];
    try {
      const url = template.replace('{z}', Z).replace('{x}', x).replace('{y}', y);
      const file = path.join(TILES, String(Z), String(x), y + '.pbf');
      const buf = await download(url, file);
      if (buf?.length) {
        for (const layer of decodeTile(buf)) {
          const wanted = WANT[layer.name];
          if (!wanted) continue;
          for (const feature of layer.features) {
            const props = {};
            for (const key of wanted) if (!['', null, undefined].includes(feature.props[key])) props[key] = feature.props[key];
            const rings = feature.geom.map(r => r.map(([gx, gy]) => point(x, y, gx, gy, layer.extent)));
            // Points yield rings[0] = [[lon,lat]], lines contain their paths,
            // polygons contain exterior rings and holes as required by build_data.py.
            if (rings.some(r => r.some(inBbox))) merged[layer.name].push({ type: feature.type, props, rings });
          }
        }
      }
    } catch (error) {
      failures.push({ x, y, error: error.message });
      console.error('FAILED', x, y, error.message);
    }
    done++;
    if (done % 10 === 0 || done === jobs.length) console.log('OSM', done + '/' + jobs.length, 'failures', failures.length);
  }
}
await Promise.all(Array.from({ length: 8 }, worker));
if (failures.length) throw new Error('OSM incomplete; refuse to replace outputs: ' + JSON.stringify(failures));
const layerStats = {};
for (const [layer, features] of Object.entries(merged)) {
  const out = { zoom: Z, bbox: BBOX, source: 'OpenFreeMap / OpenMapTiles / OpenStreetMap contributors', generatedAt, features };
  const text = JSON.stringify(out);
  await fs.writeFile(path.join(GEO, 'osm_' + layer + '.json'), text);
  layerStats[layer] = { featureCount: features.length, bytes: Buffer.byteLength(text), geometryTypes: [...new Set(features.map(f => f.type))] };
  console.log(layer, features.length, 'features', (Buffer.byteLength(text) / 1048576).toFixed(2), 'MB');
}
let cacheBytes = 0, cacheTiles = 0;
for (const x of Array.from({ length: x1 - x0 + 1 }, (_, i) => x0 + i)) {
  for (const y of Array.from({ length: y1 - y0 + 1 }, (_, i) => y0 + i)) {
    const stat = await fs.stat(path.join(TILES, String(Z), String(x), y + '.pbf'));
    cacheBytes += stat.size; cacheTiles++;
  }
}
const sources = {
  source: 'OpenFreeMap planet vector tiles; OpenMapTiles schema; OSM data attribution © OpenStreetMap contributors, ODbL',
  catalogUrl: 'https://tiles.openfreemap.org/planet', urlTemplate: template,
  attribution: tileMeta.attribution, downloadedAt: generatedAt,
  bbox: BBOX, zoom: Z, x0, x1, y0, y1,
  tileCount: cacheTiles, cacheBytes, layers: layerStats,
  geometryContract: 'features[].type: 1 point, 2 line, 3 polygon; point rings[0]=[[lon,lat]]; polygons retain exterior/hole rings; WGS84 longitude/latitude; props from corresponding OpenMapTiles layers',
};
const sourcesPath = path.join(ROOT, 'research', 'geo-sources.json');
await fs.mkdir(path.dirname(sourcesPath), { recursive: true });
let sourcesDoc = {};
try { sourcesDoc = JSON.parse(await fs.readFile(sourcesPath, 'utf8')); } catch { /* create after complete download */ }
sourcesDoc.osm = sources;
await fs.writeFile(sourcesPath, JSON.stringify(sourcesDoc));
console.log('DONE all six layers; failures', failures.length, 'cache bytes', cacheBytes);
