// 生成底图数据包 src/data/basemap.js（坐标已投影为 km，x=东，y=北；整数精度 10 米）
import fs from 'node:fs';
import path from 'node:path';
import { wgs84ToGcj02, project, simplify } from './geo.mjs';
process.chdir(path.resolve(import.meta.dirname, '..'));
const read = (f) => JSON.parse(fs.readFileSync(path.resolve('raw', f), 'utf8'));
const P = (lat, lng, gcj) => project(...(gcj ? [lat, lng] : wgs84ToGcj02(lat, lng)));
const enc = (pts) => pts.map((p) => [Math.round(p[0] * 100), Math.round(p[1] * 100)]);
const toPts = (g, gcj) => g.map((p) => P(p.lat, p.lon, gcj));
const near = (a, b, e = 0.02) => Math.hypot(a[0] - b[0], a[1] - b[1]) < e;

// 把若干条折线首尾拼接成一条
function stitch(ways) {
  const pool = ways.map((w) => w.slice());
  pool.sort((a, b) => b.length - a.length);
  let line = pool.shift();
  let grew = true;
  while (grew && pool.length) {
    grew = false;
    const end = line[line.length - 1];
    const i1 = pool.findIndex((w) => near(w[0], end));
    if (i1 >= 0) { line = line.concat(pool.splice(i1, 1)[0].slice(1)); grew = true; continue; }
    const i2 = pool.findIndex((w) => near(w[w.length - 1], end));
    if (i2 >= 0) { line = line.concat(pool.splice(i2, 1)[0].reverse().slice(1)); grew = true; continue; }
    const head = line[0];
    const i3 = pool.findIndex((w) => near(w[w.length - 1], head));
    if (i3 >= 0) { line = pool.splice(i3, 1)[0].slice(0, -1).concat(line); grew = true; continue; }
    const i4 = pool.findIndex((w) => near(w[0], head));
    if (i4 >= 0) { line = pool.splice(i4, 1)[0].reverse().slice(0, -1).concat(line); grew = true; continue; }
  }
  return { line, rest: pool };
}

// Catmull-Rom 重采样
function resample(pts, step) {
  if (pts.length < 3) return pts;
  const out = [];
  const get = (i) => pts[Math.max(0, Math.min(pts.length - 1, i))];
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = get(i - 1), p1 = get(i), p2 = get(i + 1), p3 = get(i + 2);
    const segLen = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
    const n = Math.max(1, Math.round(segLen / step));
    for (let k = 0; k < n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t;
      const f = (a, b, c, d) => 0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3);
      out.push([f(p0[0], p1[0], p2[0], p3[0]), f(p0[1], p1[1], p2[1], p3[1])]);
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
}

// 沿折线生成左右两侧偏移点
function ribbon(pts, widthFn) {
  const L = [], R = [];
  for (let i = 0; i < pts.length; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
    let dx = b[0] - a[0], dy = b[1] - a[1];
    const len = Math.hypot(dx, dy) || 1;
    dx /= len; dy /= len;
    const w = widthFn(pts[i]) / 2;
    L.push([pts[i][0] - dy * w, pts[i][1] + dx * w]);
    R.push([pts[i][0] + dy * w, pts[i][1] - dx * w]);
  }
  return { L, R };
}

// ---------- 行政区 ----------
const dj = read('shanghai_districts.json');
const districts = dj.features.map((f) => {
  const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
  const rings = [];
  for (const poly of polys) {
    const ring = poly[0].map((c) => project(c[1], c[0]));
    if (ring.length > 3 && near(ring[0], ring[ring.length - 1])) ring.pop();
    const s = simplify(ring.concat([ring[0]]), 0.03).slice(0, -1);
    if (s.length >= 3) rings.push(enc(s));
  }
  const c = f.properties.center;
  return { name: f.properties.name, adcode: f.properties.adcode, center: project(c[1], c[0]).map((v) => +v.toFixed(3)), rings };
});

// ---------- 黄浦江 ----------
const riverWays = read('osm_river_line.json').elements.filter((e) => e.geometry && e.tags.name === '黄浦江').map((e) => toPts(e.geometry, false));
const riverJoined = stitch(riverWays);
let riverLine = riverJoined.line;
// 保证从上游到下游（北端 y 更大）
if (riverLine[0][1] > riverLine[riverLine.length - 1][1]) riverLine = riverLine.slice().reverse();
const riverSmooth = resample(simplify(riverLine, 0.02), 0.12);
const latOf = (p) => 31.23 - p[1] / 110.574;
const ramp = (v, a, b) => Math.max(0, Math.min(1, (v - a) / (b - a)));
const riverW = (p) => { const la = latOf(p); return 0.26 + 0.18 * ramp(la, 30.98, 31.12) + 0.04 * ramp(la, 31.18, 31.28) + 0.5 * ramp(la, 31.33, 31.41); };
const river = ribbon(riverSmooth, riverW);

// ---------- 苏州河 ----------
const suzhouWays = read('osm_suzhou.json').elements.filter((e) => e.geometry).map((e) => toPts(e.geometry, false));
const suzhouJoined = stitch(suzhouWays);
const suzhouSmooth = resample(simplify(suzhouJoined.line, 0.015), 0.08);
const suzhou = ribbon(suzhouSmooth, () => 0.085);

// ---------- 湖泊 ----------
const lakes = [];
for (const el of read('osm_lakes.json').elements) {
  const ways = [];
  if (el.geometry) ways.push(toPts(el.geometry, false));
  for (const m of el.members || []) if (m.geometry && (m.role === 'outer' || !m.role)) ways.push(toPts(m.geometry, false));
  const st = stitch(ways);
  const ring = st.line;
  if (ring.length > 3 && near(ring[0], ring[ring.length - 1], 0.05)) {
    const s = simplify(ring.concat([ring[0]]), 0.03).slice(0, -1);
    lakes.push({ name: el.tags.name, ring: enc(s), rest: st.rest.length });
  }
}

// ---------- 地铁 ----------
const metroMap = new Map();
for (const el of read('osm_metro.json').elements) {
  const tg = el.tags || {};
  const ref = tg.ref || tg.name;
  if (!ref) continue;
  const key = String(ref).trim();
  if (!metroMap.has(key)) metroMap.set(key, { ref: key, name: tg.name || '', colour: tg.colour || '#cccccc', lines: [] });
  const m = metroMap.get(key);
  if (!m.colour || m.colour === '#cccccc') m.colour = tg.colour || m.colour;
  for (const mem of el.members || []) {
    if (!mem.geometry || mem.geometry.length < 2) continue;
    const pts = simplify(toPts(mem.geometry, false), 0.035);
    if (pts.length >= 2) m.lines.push(enc(pts));
  }
}
const metro = [...metroMap.values()].filter((m) => m.lines.length).sort((a, b) => parseFloat(a.ref) - parseFloat(b.ref));

// ---------- 道路 ----------
function roads(file, tol) {
  if (!fs.existsSync(path.resolve('raw', file))) return [];
  const out = [];
  for (const el of read(file).elements) {
    if (!el.geometry || el.geometry.length < 2) continue;
    const pts = simplify(toPts(el.geometry, false), tol);
    if (pts.length < 2) continue;
    let len = 0;
    for (let i = 1; i < pts.length; i++) len += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    if (len < 0.25) continue;
    out.push(enc(pts));
  }
  return out;
}
const roadData = { primary: roads('osm_primary.json', 0.04), trunk: roads('osm_trunk_core.json', 0.06), motorway: roads('osm_motorway.json', 0.09) };

const count = (arr) => arr.reduce((a, l) => a + l.length, 0);
const data = {
  origin: { lat: 31.23, lng: 121.47 },
  districts,
  river: { L: enc(river.L), R: enc(river.R) },
  suzhou: { L: enc(suzhou.L), R: enc(suzhou.R) },
  lakes,
  metro,
  roads: roadData
};
fs.mkdirSync('src/data', { recursive: true });
fs.writeFileSync('src/data/basemap.js', '// 自动生成：scripts/build-basemap.mjs\nexport const BASEMAP = ' + JSON.stringify(data) + ';\n');
console.log('districts', districts.length, 'rings', districts.reduce((a, d) => a + d.rings.length, 0), 'pts', districts.reduce((a, d) => a + count(d.rings), 0));
console.log('river ways', riverWays.length, 'joined', riverLine.length, 'smooth', riverSmooth.length, 'rest', riverJoined.rest.length, 'start', riverSmooth[0].map((v) => v.toFixed(1)), 'end', riverSmooth[riverSmooth.length - 1].map((v) => v.toFixed(1)));
console.log('suzhou pts', suzhouSmooth.length, 'rest', suzhouJoined.rest.length);
console.log('lakes', lakes.map((l) => l.name + ':' + l.ring.length + (l.rest ? ' rest' + l.rest : '')).join(', '));
console.log('metro', metro.map((m) => m.ref + '(' + m.lines.length + '/' + count(m.lines) + 'pts ' + m.colour + ')').join(' '));
console.log('roads primary', roadData.primary.length, count(roadData.primary), 'trunk', roadData.trunk.length, count(roadData.trunk), 'motorway', roadData.motorway.length, count(roadData.motorway));
console.log('basemap.js bytes', fs.statSync('src/data/basemap.js').size);