// Rebuild only when the source geography changes. See README for DataV / Mapzen inputs.
import fs from 'node:fs/promises';
import path from 'node:path';
import sharp from 'sharp';
import { root, regions } from './guides.mjs';

const data = path.resolve(process.argv[2] || '.tmp');
const site = path.join(root, 'site');
const { features } = JSON.parse(await fs.readFile(path.join(data, 'china.geojson'), 'utf8'));
const deg = Math.PI / 180;
const { sin, cos, sqrt, atan2, asin, asinh, tan, round, floor, min, max } = Math;

// Spherical Albers equal-area projection, standard parallels 25°N and 47°N.
const n = (sin(25 * deg) + sin(47 * deg)) / 2;
const C = cos(25 * deg) ** 2 + 2 * n * sin(25 * deg);
const scale = 1322;
const originX = 543.5, originY = -1389.2;
function project([lon, lat]) {
  const angle = (lon - 105) * deg * n;
  const r = scale * sqrt(C - 2 * n * sin(lat * deg)) / n;
  return [originX + r * sin(angle), originY + r * cos(angle)];
}
function inverse(x, y) {
  const u = (x - originX) / scale, v = (y - originY) / scale;
  return [105 + atan2(u, v) / n / deg, asin((C - n*n*(u*u+v*v)) / (2*n)) / deg];
}

const polygons = f => f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
const pathFor = (polys, transform) => polys.flatMap(poly => poly.map(ring => {
  const coords = ring.map(transform).map(([x,y]) => round(x*10)/10 + ',' + round(y*10)/10);
  if (coords[0] === coords.at(-1)) coords.pop();
  return 'M' + coords.join(' ') + 'Z';
})).join('');
const routes = {};
for (const r of regions) {
  const matches = features.filter(f => f.properties.name.startsWith(r.name));
  if (matches.length !== 1) throw Error('Boundary mismatch for ' + r.name);
  const parts = polygons(matches[0]);
  const main = r.name === '海南' ? parts.filter(p => p[0].some(([,y]) => y >= 18)) : parts;
  routes[r.id] = pathFor(main, project);
}
const dashes = polygons(features.find(f => f.properties.adcode === '100000_JD'));
const sea = dashes.filter(p => p[0][0][1] > 19);
const inset = ([lon,lat]) => [943 + (lon-106)*8.1, 634 + (25-lat)*9.1];
const islands = features.filter(f => ['海南省','台湾省'].includes(f.properties.name)).flatMap(polygons);
const geometry = {
  routes, sea: pathFor(sea, project),
  islands: pathFor(islands, inset), maritime: pathFor(dashes, inset)
};
await fs.writeFile(path.join(site, 'atlas-geometry.json'), JSON.stringify(geometry,null,1)+'\n');

// Decode Terrarium elevations in metres, then sample in the same projection as the paths.
const tiles = new Map();
const tileDir = path.join(data, 'terrain');
for (const file of await fs.readdir(tileDir)) {
  const match = /^(\d+)-(\d+)\.png$/.exec(file);
  if (!match) continue;
  const pixels = await sharp(path.join(tileDir,file)).removeAlpha().raw().toBuffer();
  if (pixels.length !== 256*256*3) throw Error('Unexpected tile: ' + file);
  tiles.set(+match[1]*32 + +match[2], pixels);
}
for (let x=22;x<=28;x++) for (let y=10;y<=14;y++) {
  if ((x===28 && y!==11) || (y===14 && x<24)) continue;
  if (!tiles.has(x*32+y)) throw Error('Missing terrain tile '+x+'-'+y);
}
function metres(x,y) {
  const tile = tiles.get((x>>8)*32 + (y>>8));
  if (!tile) return 0;
  const offset = ((y&255)*256 + (x&255))*3;
  return max(0,tile[offset]*256 + tile[offset+1] + tile[offset+2]/256 - 32768);
}
function sample(lon,lat) {
  const x = (lon+180)/360 * 8192 - .5;
  const y = (1 - asinh(tan(lat*deg))/Math.PI) * 4096 - .5;
  const u = floor(x), v = floor(y), dx = x-u, dy = y-v;
  return (1-dy)*((1-dx)*metres(u,v)+dx*metres(u+1,v)) + dy*((1-dx)*metres(u,v+1)+dx*metres(u+1,v+1));
}
const width = 1530, height = 1290;
const dem = new Float32Array(width*height);
for (let y=0; y<height; y++) for (let x=0; x<width; x++) {
  dem[y*width+x] = sample(...inverse((x+.5)/1.5-10, (y+.5)/1.5-10));
}

const colors = [
  [0, 139,185,159], [300, 115,165,139], [1100, 143,171,129],
  [2400, 194,187,141], [3900, 213,190,151], [5200, 226,211,184], [8500, 251,249,238]
];
const rgb = Buffer.alloc(width*height*3);
for (let i=0; i<dem.length; ++i) {
  const h = dem[i];
  const j = colors.findIndex(row => h <= row[0] && row[0]>0);
  const lo = colors[j-1], hi = colors[j];
  const mix = (h-lo[0])/(hi[0]-lo[0]);
  // Northwest light, with a soft shoulder for the steepest slopes.
  const slope = (dem[i+1]-dem[i-1]) + (dem[i+width]-dem[i-width]);
  const light = 50 * Math.tanh(slope / 1050);
  for (let k=0;k<3;k++) rgb[3*i+k] = min(255,max(0,round(lo[k+1]*(1-mix) + hi[k+1]*mix + light)));
}
await sharp(rgb,{raw:{width,height,channels:3}}).webp({quality:90}).toFile(path.join(site,'atlas-relief.webp'));
console.log('Prepared', Object.keys(routes).length, 'regions and projected relief.');