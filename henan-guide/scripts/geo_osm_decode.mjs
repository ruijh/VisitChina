// Decode real OpenFreeMap z10 MVT tiles with @mapbox/vector-tile; expand global tile coords to WGS84 via feature.toGeoJSON(x,y,z)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { PbfReader } from 'pbf';
import { VectorTile } from '@mapbox/vector-tile';
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const OSM = path.join(ROOT, 'data', 'geo', 'osm');
const man = JSON.parse(fs.readFileSync(path.join(OSM, 'tiles-manifest.json'), 'utf8'));
const TARGETS = ['place', 'water', 'waterway', 'water_name', 'mountain_peak', 'park'];
const KEEP = new Set(['name', 'name:zh', 'name:zh-Hans', 'name:zh-Hant', 'name:en', 'name:latin', 'class', 'subclass', 'rank', 'ele', 'population', 'capital', 'type', 'natural', 'water', 'waterway', 'intermittent', 'leisure', 'protection_title', 'protection_class', 'sport', 'tourism', 'historic', 'landuse', 'place', 'is_capital', 'wiki', 'wikidata', 'bridge', 'tunnel']);
const bbox = man.bbox; // padded lon/lat [lon0,lat0,lon1,lat1]
const PAD = 0.06;
const bb = [bbox[0] - PAD, bbox[1] - PAD, bbox[2] + PAD, bbox[3] + PAD];
function pruneProps(p) { const o = {}; for (const k of Object.keys(p)) { if (KEEP.has(k) || k.startsWith('name:')) { const v = p[k]; if (typeof v === 'string') o[k] = v.slice(0, 80); else if (typeof v === 'number' || typeof v === 'boolean') o[k] = v; } } return o; }
function geomBbox(g) {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  const walk = (c) => { if (typeof c[0] === 'number') { if (c[0] < x0) x0 = c[0]; if (c[0] > x1) x1 = c[0]; if (c[1] < y0) y0 = c[1]; if (c[1] > y1) y1 = c[1]; } else for (const k of c) walk(k); };
  if (g && g.coordinates) walk(g.coordinates);
  return [x0, y0, x1, y1];
}
const out = Object.fromEntries(TARGETS.map(t => [t, []]));
const perLayer = Object.fromEntries(TARGETS.map(t => [t, { fetched: 0, droppedOutsideBbox: 0, kept: 0, tilesWithLayer: 0, tilesWithoutLayer: 0 }]));
const layerNamesAll = new Set(); let tilesDecoded = 0, tilesEmpty = 0, tilesFailed = 0, tilesMissingFile = 0; const decodeErrors = [];
let tilesWith = Object.fromEntries(TARGETS.map(t => [t, []]));
for (const r of man.results) {
  if (r.status === 'failed') { tilesFailed++; continue; }
  const file = path.join(OSM, 'tiles', '10', String(r.x), r.y + '.pbf');
  if (r.status === 'empty' || !fs.existsSync(file)) { tilesEmpty++; continue; }
  let tile;
  try { tile = new VectorTile(new PbfReader(fs.readFileSync(file))); } catch (e) { decodeErrors.push({ x: r.x, y: r.y, error: String(e).slice(0, 120) }); continue; }
  tilesDecoded++;
  const names = Object.keys(tile.layers); for (const n of names) layerNamesAll.add(n);
  for (const t of TARGETS) {
    const layer = tile.layers[t];
    if (!layer) { perLayer[t].tilesWithoutLayer++; continue; }
    perLayer[t].tilesWithLayer++; tilesWith[t].push([r.x, r.y]);
    for (let i = 0; i < layer.length; i++) {
      perLayer[t].fetched++;
      let f; try { f = layer.feature(i); } catch (e) { continue; }
      let gj; try { gj = f.toGeoJSON(r.x, r.y, 10); } catch (e) { continue; }
      const gb = geomBbox(gj.geometry);
      if (gb[2] < bb[0] || gb[0] > bb[2] || gb[3] < bb[1] || gb[1] > bb[3]) { perLayer[t].droppedOutsideBbox++; continue; }
      out[t].push({ x: r.x, y: r.y, g: gj.geometry, p: pruneProps(f.properties || {}) });
      perLayer[t].kept++;
    }
  }
}
const stats = { tilesDecoded, tilesEmpty, tilesFailed, tilesMissingFile, decodeErrors, layerNamesObserved: [...layerNamesAll].sort(), perLayer, tilesWithLayerLists: tilesWith,
  coordinateNote: 'MVT decoded with @mapbox/vector-tile VectorTileFeature.toGeoJSON(x,y,z): global tile coords expanded then inverse Web-Mercator to WGS84 lon/lat (lon = gx/2^z*360-180, lat = atan(sinh(pi*(1-2*gy/2^z))))' };
fs.writeFileSync(path.join(OSM, 'raw-extract.json'), JSON.stringify({ stats, layers: out }));
fs.writeFileSync(path.join(OSM, 'decode-stats.json'), JSON.stringify(stats, null, 1));
for (const t of TARGETS) console.log(t.padEnd(14), JSON.stringify(perLayer[t]));
console.log('tilesDecoded', tilesDecoded, 'empty', tilesEmpty, 'failed', tilesFailed, 'decodeErrors', decodeErrors.length, 'layersObserved', [...layerNamesAll].join(','));
