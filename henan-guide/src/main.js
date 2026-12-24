import * as THREE from 'three';

const DATA = window.__HENAN_DATA__;
const GEO = DATA.geo, OSM = GEO.osm, GWEB = GEO.geoWeb, STATIONS = DATA.stations;
const canvas = document.getElementById('scene');
const detailEl = document.getElementById('detail');
const sidebarEl = document.getElementById('sidebar');
const listEl = document.getElementById('stationList');
const labelsEl = document.getElementById('labels');
const tooltipEl = document.getElementById('tooltip');
const toastEl = document.getElementById('toast');
const tourbarEl = document.getElementById('tourbar');
const tourTextEl = document.getElementById('tourText');
const layerPop = document.getElementById('layerPop');
const legendEl = document.getElementById('legend');
const loadingEl = document.getElementById('loading');
const btnTour = document.getElementById('btnTour');
const btnNext = document.getElementById('btnNext');
const btnLayers = document.getElementById('btnLayers');
const btnSidebar = document.getElementById('btnSidebar');
const btnCollapse = document.getElementById('btnCollapse');

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const mk = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined && text !== null) e.textContent = text; return e; };
const isMobile = () => window.innerWidth <= 900;

// ---------------- base64 / terrain ----------------
function b64ToBytes(b64) {
  const bin = atob(b64); const len = bin.length; const bytes = new Uint8Array(len);
  for (let i = 0; i < len; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}
const CENTER = GWEB.center;
const KM_LON = 111.32 * Math.cos(CENTER[1] * Math.PI / 180);
const KM_LAT = 111.13;
const VE = 16;
const T = GEO.terrain;
const TW = T.w, TH = T.h, TB = T.bbox;
const grid = (() => {
  const tb = b64ToBytes(T.gridB64); const dv = new DataView(tb.buffer, tb.byteOffset, tb.byteLength);
  const n = tb.byteLength >> 1; const out = new Int16Array(n);
  for (let i = 0; i < n; i++) out[i] = dv.getInt16(i * 2, true);
  return out;
})();
function elevAt(lon, lat) {
  const fx = clamp((lon - TB[0]) / (TB[2] - TB[0]), 0, 1) * (TW - 1);
  const fy = clamp((TB[3] - lat) / (TB[3] - TB[1]), 0, 1) * (TH - 1);
  const x0 = Math.floor(fx), y0 = Math.floor(fy), x1 = Math.min(TW - 1, x0 + 1), y1 = Math.min(TH - 1, y0 + 1);
  const tx = fx - x0, ty = fy - y0;
  const h00 = grid[y0 * TW + x0], h10 = grid[y0 * TW + x1], h01 = grid[y1 * TW + x0], h11 = grid[y1 * TW + x1];
  return (h00 * (1 - tx) + h10 * tx) * (1 - ty) + (h01 * (1 - tx) + h11 * tx) * ty;
}
const elevM = (lon, lat) => Math.max(0, elevAt(lon, lat));
const yOf = (lon, lat) => elevM(lon, lat) / 1000 * VE;
const px = lon => (lon - CENTER[0]) * KM_LON;
const pz = lat => -(lat - CENTER[1]) * KM_LAT;
const xz = (lon, lat) => [px(lon), pz(lat)];

function pointInRing(x, y, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i][0], yi = ring[i][1], xj = ring[j][0], yj = ring[j][1];
    if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) inside = !inside;
  }
  return inside;
}
function inProvince(lon, lat) {
  for (const poly of GWEB.province.polygons) {
    if (!pointInRing(lon, lat, poly[0])) continue;
    let hole = false;
    for (let k = 1; k < poly.length; k++) { if (pointInRing(lon, lat, poly[k])) { hole = true; break; } }
    if (!hole) return true;
  }
  return false;
}

// ---------------- renderer / scene ----------------
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
} catch (err) {
  loadingEl.innerHTML = '<p>当前环境不支持 WebGL，无法渲染三维地图。</p>';
  throw err;
}
renderer.setClearColor(0x000000, 0);
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42, 1, 1, 8000);

// ---------------- terrain mesh ----------------
const RAMP = [
  [0, [0.180, 0.420, 0.322]], [60, [0.290, 0.518, 0.376]], [120, [0.494, 0.635, 0.408]], [220, [0.725, 0.706, 0.463]],
  [420, [0.714, 0.596, 0.376]], [700, [0.631, 0.482, 0.349]], [1100, [0.561, 0.416, 0.361]], [1600, [0.608, 0.416, 0.388]], [2200, [0.773, 0.557, 0.486]]
];
function rampColor(h) {
  if (h <= RAMP[0][0]) return RAMP[0][1];
  for (let i = 1; i < RAMP.length; i++) {
    if (h <= RAMP[i][0]) {
      const t = (h - RAMP[i - 1][0]) / (RAMP[i][0] - RAMP[i - 1][0]);
      const a = RAMP[i - 1][1], b = RAMP[i][1];
      return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
    }
  }
  return RAMP[RAMP.length - 1][1];
}
const cellWm = (TB[2] - TB[0]) * KM_LON * 1000 / (TW - 1);
const cellHm = (TB[3] - TB[1]) * KM_LAT * 1000 / (TH - 1);
function shadeAt(gx, gy) {
  const xl = Math.max(0, gx - 1), xr = Math.min(TW - 1, gx + 1), yu = Math.max(0, gy - 1), yd = Math.min(TH - 1, gy + 1);
  const dhde = (grid[gy * TW + xr] - grid[gy * TW + xl]) / ((xr - xl) * cellWm);
  const dhdn = (grid[yu * TW + gx] - grid[yd * TW + gx]) / ((yd - yu) * cellHm);
  const B = 2.6;
  const nx = -dhde * B, ny = 1, nz = -dhdn * B;
  const len = Math.sqrt(nx * nx + ny * ny + nz * nz);
  const dot = (nx * -0.50 + ny * 0.72 + nz * 0.42) / (len * 0.972);
  return clamp(0.60 + 0.64 * Math.max(0, dot), 0.50, 1.26);
}
const terrainGroup = new THREE.Group();
{
  const step = 2;
  const cols = Math.floor((TW - 1) / step) + 1, rows = Math.floor((TH - 1) / step) + 1;
  const pos = new Float32Array(cols * rows * 3), col = new Float32Array(cols * rows * 3);
  let insideCount = 0, hmin = 1e9, hmax = -1e9;
  for (let r = 0; r < rows; r++) {
    const gy = Math.min(TH - 1, r * step);
    const lat = TB[3] - gy / (TH - 1) * (TB[3] - TB[1]);
    for (let c = 0; c < cols; c++) {
      const gx = Math.min(TW - 1, c * step);
      const lon = TB[0] + gx / (TW - 1) * (TB[2] - TB[0]);
      const h = grid[gy * TW + gx];
      const i = (r * cols + c) * 3;
      pos[i] = px(lon); pos[i + 1] = h / 1000 * VE; pos[i + 2] = pz(lat);
      const sh = shadeAt(gx, gy); const rc = rampColor(h);
      const ins = inProvince(lon, lat);
      if (ins) { insideCount++; if (h < hmin) hmin = h; if (h > hmax) hmax = h; col[i] = clamp(rc[0] * sh, 0, 1); col[i + 1] = clamp(rc[1] * sh, 0, 1); col[i + 2] = clamp(rc[2] * sh, 0, 1); }
      else { col[i] = clamp(rc[0] * 0.26 * sh + 0.018, 0, 1); col[i + 1] = clamp(rc[1] * 0.30 * sh + 0.030, 0, 1); col[i + 2] = clamp(rc[2] * 0.40 * sh + 0.062, 0, 1); }
    }
  }
  const idx = [];
  for (let r = 0; r < rows - 1; r++) for (let c = 0; c < cols - 1; c++) {
    const a = r * cols + c, b = a + 1, d = a + cols, e = d + 1;
    idx.push(a, d, b, b, d, e);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeBoundingSphere();
  const mesh = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true }));
  terrainGroup.add(mesh);
  DATA._terrainStats = { cols, rows, insideVertices: insideCount, hmin: Math.round(hmin), hmax: Math.round(hmax) };
}
scene.add(terrainGroup);

// ---------------- province skirt (relief block edge) ----------------
{
  const pos = [], col = [];
  const topC = [0.168, 0.275, 0.44], botC = [0.024, 0.048, 0.09];
  for (const poly of GWEB.province.polygons) {
    const ring = poly[0]; const n = ring.length;
    for (let i = 0; i < n - 1; i++) {
      const a = ring[i], b = ring[i + 1];
      const ax = px(a[0]), az = pz(a[1]), bx = px(b[0]), bz = pz(b[1]);
      const ay = yOf(a[0], a[1]) + 0.32, by = yOf(b[0], b[1]) + 0.32, yb = -5.5;
      pos.push(ax, ay, az, bx, by, bz, bx, yb, bz, ax, ay, az, bx, yb, bz, ax, yb, az);
      col.push(topC[0], topC[1], topC[2], topC[0], topC[1], topC[2], botC[0], botC[1], botC[2], topC[0], topC[1], topC[2], botC[0], botC[1], botC[2], botC[0], botC[1], botC[2]);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide }));
  m.renderOrder = 1; scene.add(m);
}

// ---------------- ribbon helpers ----------------
function ringRibbonPositions(ring, width, yOff, closed, out) {
  const n = ring.length; const L = [], R = [];
  const segN = n - 1;
  for (let i = 0; i < n; i++) {
    let ip = i - 1, inx = i + 1;
    if (closed) { if (i === 0) ip = segN - 1; if (i === n - 1) inx = 1; }
    ip = Math.max(0, Math.min(n - 1, ip)); inx = Math.max(0, Math.min(n - 1, inx));
    const p0 = ring[ip], p1 = ring[inx];
    let tx = px(p1[0]) - px(p0[0]), tz = pz(p1[1]) - pz(p0[1]);
    const len = Math.hypot(tx, tz) || 1; tx /= len; tz /= len;
    const nx = -tz, nz = tx;
    const cx = px(ring[i][0]), cz = pz(ring[i][1]);
    const y = yOf(ring[i][0], ring[i][1]) + yOff;
    L.push([cx + nx * width, y, cz + nz * width]); R.push([cx - nx * width, y, cz - nz * width]);
  }
  for (let i = 0; i < n - 1; i++) {
    out.push(L[i][0], L[i][1], L[i][2], R[i][0], R[i][1], R[i][2], L[i + 1][0], L[i + 1][1], L[i + 1][2]);
    out.push(R[i][0], R[i][1], R[i][2], R[i + 1][0], R[i + 1][1], R[i + 1][2], L[i + 1][0], L[i + 1][1], L[i + 1][2]);
  }
}
function makeRibbonMesh(positions, color, opacity, order) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color, transparent: opacity < 1, opacity, side: THREE.DoubleSide, depthWrite: opacity >= 1, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
  m.renderOrder = order || 4; return m;
}
// province glow + main golden boundary
{
  const pGlow = [], pMain = [];
  for (const poly of GWEB.province.polygons) {
    ringRibbonPositions(poly[0], 2.6, 0.42, true, pGlow);
    ringRibbonPositions(poly[0], 0.62, 0.55, true, pMain);
  }
  const glow = makeRibbonMesh(pGlow, 0xffb654, 0.16, 4); glow.material.depthWrite = false;
  const main = makeRibbonMesh(pMain, 0xffd27d, 0.96, 5);
  scene.add(glow); scene.add(main);
}
// city boundaries
const cityGroup = new THREE.Group();
{
  const p = [];
  for (const c of GWEB.cities) for (const poly of c.polygons) ringRibbonPositions(poly[0], 0.24, 0.20, true, p);
  const mesh = makeRibbonMesh(p, 0xa9bad2, 0.30, 3); mesh.material.depthWrite = false;
  cityGroup.add(mesh); scene.add(cityGroup);
}

// ---------------- water polygons / parks ----------------
function addAreaPolygons(features, yOff, material, order) {
  const pos = [], idx = [];
  for (const f of features) {
    for (const poly of f.poly) {
      if (!poly.length || poly[0].length < 4) continue;
      const contour = poly[0].map(p => new THREE.Vector2(p[0], p[1]));
      const holes = poly.slice(1).map(h => h.map(p => new THREE.Vector2(p[0], p[1])));
      let faces;
      try { faces = THREE.ShapeUtils.triangulateShape(contour, holes); } catch (e) { continue; }
      if (!faces || !faces.length) continue;
      const all = contour.concat.apply(contour, holes);
      const base = pos.length / 3;
      for (const p of all) pos.push(px(p.x), yOf(p.x, p.y) + yOff, pz(p.y));
      for (const f2 of faces) idx.push(base + f2[0], base + f2[1], base + f2[2]);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  const m = new THREE.Mesh(g, material); m.renderOrder = order; return { mesh: m, vertices: pos.length / 3, triangles: idx.length / 3 };
}
const waterGroup = new THREE.Group();
{
  const waterMat = new THREE.MeshBasicMaterial({ color: 0x2f8ed8, transparent: true, opacity: 0.88, side: THREE.DoubleSide, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 });
  const r1 = addAreaPolygons(OSM.water, 0.30, waterMat, 2);
  waterGroup.add(r1.mesh); DATA._waterStats = { polygons: OSM.water.length, vertices: r1.vertices, triangles: r1.triangles };
  // waterway ribbons
  const pos = [];
  for (const w of OSM.waterway) for (const line of w.lines) {
    if (line.length < 2) continue;
    ringRibbonPositions(line, 0.26, 0.26, false, pos);
  }
  const mesh = makeRibbonMesh(pos, 0x4fb2ee, 0.82, 3); mesh.material.depthWrite = false;
  waterGroup.add(mesh); DATA._waterwayStats = { features: OSM.waterway.length, ribbonVertices: pos.length / 3 };
  scene.add(waterGroup);
}
const parkGroup = new THREE.Group();
{
  const parkMat = new THREE.MeshBasicMaterial({ color: 0x58c07a, transparent: true, opacity: 0.20, side: THREE.DoubleSide, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
  const r = addAreaPolygons(OSM.park, 0.16, parkMat, 1);
  parkGroup.add(r.mesh); DATA._parkStats = { features: OSM.park.length, vertices: r.vertices, triangles: r.triangles };
  scene.add(parkGroup);
}

// ---------------- stations: lookup & pins ----------------
const stationById = {};
STATIONS.forEach(s => { stationById[s.id] = s; });
const pinGroup = new THREE.Group(); scene.add(pinGroup);
const pins = {};
const hitList = [];
function makeGlowTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,250,235,0.95)'); gr.addColorStop(0.22, 'rgba(255,214,150,0.62)'); gr.addColorStop(0.55, 'rgba(255,170,80,0.2)'); gr.addColorStop(1, 'rgba(255,150,60,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c); tex.needsUpdate = true; return tex;
}
const glowTex = makeGlowTexture();
const COL_H = 21, HEAD_DY = COL_H + 2.4;
const COL_GEO = new THREE.CylinderGeometry(0.8, 1.35, COL_H, 12);
const HEAD_GEO = new THREE.SphereGeometry(2.75, 20, 14);
const RING_GEO = new THREE.RingGeometry(3.4, 4.9, 32);
const HIT_GEO = new THREE.SphereGeometry(6.6, 10, 8);
for (const s of STATIONS) {
  const [x, z] = xz(s.lon, s.lat);
  const baseY = yOf(s.lon, s.lat) + 0.35;
  const g = new THREE.Group(); g.position.set(x, baseY, z);
  const colMat = new THREE.MeshBasicMaterial({ color: 0xf3a94b });
  const column = new THREE.Mesh(COL_GEO, colMat); column.position.y = COL_H / 2; g.add(column);
  const headMat = new THREE.MeshBasicMaterial({ color: 0xffd98d });
  const head = new THREE.Mesh(HEAD_GEO, headMat); head.position.y = HEAD_DY; g.add(head);
  const glowMat = new THREE.SpriteMaterial({ map: glowTex, color: 0xffbf66, blending: THREE.AdditiveBlending, transparent: true, opacity: 0.72, depthWrite: false, depthTest: false });
  const glow = new THREE.Sprite(glowMat); glow.scale.set(16, 16, 1); glow.position.y = HEAD_DY; glow.renderOrder = 8; g.add(glow);
  const ringMat = new THREE.MeshBasicMaterial({ color: 0xffd27d, transparent: true, opacity: 0.6, side: THREE.DoubleSide, depthWrite: false });
  const ring = new THREE.Mesh(RING_GEO, ringMat); ring.rotation.x = -Math.PI / 2; ring.position.y = 0.5; ring.renderOrder = 6; g.add(ring);
  const hit = new THREE.Mesh(HIT_GEO, new THREE.MeshBasicMaterial({ visible: false }));
  hit.position.y = HEAD_DY; hit.userData.stationId = s.id; g.add(hit);
  pinGroup.add(g); hitList.push(hit);
  pins[s.id] = { group: g, column, head, glow, ring, hit, baseY, x, z, colMat, headMat, glowMat, ringMat, headPos: new THREE.Vector3(x, baseY + HEAD_DY, z), labelPos: new THREE.Vector3(x, baseY + HEAD_DY + 5.6, z) };
}

// ---------------- labels ----------------
const labelItems = [];
const PREFECT = ['郑州市', '开封市', '洛阳市', '平顶山市', '安阳市', '鹤壁市', '新乡市', '焦作市', '濮阳市', '许昌市', '漯河市', '三门峡市', '南阳市', '商丘市', '信阳市', '周口市', '驻马店市', '济源市'];
function addLabel(opts) {
  const el = mk('div', 'lbl ' + opts.cls); if (opts.html) el.innerHTML = opts.html; else el.textContent = opts.text;
  labelsEl.appendChild(el);
  const item = Object.assign({ el, w: 60, h: 18, shown: false }, opts);
  labelItems.push(item); return item;
}
STATIONS.forEach(s => {
  const L = addLabel({ cls: 'lbl-station', html: '<i>' + String(s.order).padStart(2, '0') + '</i><span></span>', kind: 'station', stationId: s.id, prio: 1000, pos: pins[s.id].labelPos });
  L.el.querySelector('span').textContent = s.name;
});
// peaks
{
  const peaks = (OSM.meta.peak || []).slice();
  const withEle = peaks.filter(p => p.ele !== null && p.ele !== undefined).sort((a, b) => b.ele - a.ele).slice(0, 22);
  const chosen = withEle.slice();
  const fam = ['嵩山', '少室山', '太行山', '王屋山', '天坛山', '云台山', '白云山', '尧山', '石人山', '鸡公山', '芒砀山', '嵖岈山', '神农山', '桐柏山', '大别山', '伏牛山', '崤山', '熊耳山'];
  const have = new Set(chosen.map(p => p.n));
  for (const nm of fam) {
    if (have.has(nm)) continue;
    const p = peaks.find(q => q.n === nm && !have.has(q.n));
    if (p) { chosen.push(p); have.add(p.n); }
    if (chosen.length >= 30) break;
  }
  for (const p of chosen) {
    const txt = '▲ ' + p.n + (p.ele ? ' ' + Math.round(p.ele) + ' m' : '');
    addLabel({ cls: 'lbl-peak', text: txt, kind: 'peak', prio: 430 + Math.min(60, (p.ele || 200) / 40), pos: new THREE.Vector3(px(p.lon), yOf(p.lon, p.lat) + 2.4, pz(p.lat)), maxDist: 1150, cat: 'peaks' });
  }
}
// lake / reservoir names
for (const w of (OSM.meta.waterName || [])) {
  addLabel({ cls: 'lbl-water', text: '≈ ' + w.n, kind: 'water', prio: 405, pos: new THREE.Vector3(px(w.lon), yOf(w.lon, w.lat) + 1.2, pz(w.lat)), maxDist: 900, cat: 'water' });
}
// river names (longest named lines)
{
  const byName = new Map();
  for (const w of OSM.waterway) {
    if (!w.n) continue;
    for (const line of w.lines) {
      let len = 0; for (let i = 1; i < line.length; i++) len += Math.hypot(line[i][0] - line[i - 1][0], (line[i][1] - line[i - 1][1]) * 0.8);
      const rec = byName.get(w.n) || { n: w.n, total: 0, best: 0, mid: null };
      rec.total += len;
      if (len > rec.best) { rec.best = len; const m = line[Math.floor(line.length / 2)]; rec.mid = m; }
      byName.set(w.n, rec);
    }
  }
  const list = Array.from(byName.values()).filter(r => r.mid).sort((a, b) => b.total - a.total).slice(0, 20);
  for (const r of list) addLabel({ cls: 'lbl-waterway', text: r.n, kind: 'waterway', prio: 380 + Math.min(20, r.total * 3), pos: new THREE.Vector3(px(r.mid[0]), yOf(r.mid[0], r.mid[1]) + 1.1, pz(r.mid[1])), maxDist: 1000, cat: 'water' });
}
// places
{
  const pre = new Set(PREFECT);
  for (const p of (OSM.meta.place || [])) {
    let cls = 'lbl-place', prio = 300 - (p.r || 50) * 2, maxDist = 230, minDist = 70;
    const isPre = pre.has(p.n);
    if (isPre) { cls += ' prefect'; prio = 760; maxDist = 1600; minDist = 0; }
    else if (p.c === 'city') { prio = 580 - (p.r || 50) * 3 - (p.pop > 200000 ? 40 : 0); maxDist = 560; minDist = 0; }
    else { cls += ' town'; prio = 330 - (p.r || 50) * 2; maxDist = 235; minDist = 55; }
    addLabel({ cls, text: p.n, kind: 'place', prio, pos: new THREE.Vector3(px(p.lon), yOf(p.lon, p.lat) + 1.6, pz(p.lat)), maxDist, minDist, cat: 'places' });
  }
}
// parks
{
  const items = (OSM.park || []).filter(p => p.n).map(p => {
    let minx = 999, maxx = -999, miny = 999, maxy = -999;
    for (const poly of p.poly) for (const q of poly[0]) { if (q[0] < minx) minx = q[0]; if (q[0] > maxx) maxx = q[0]; if (q[1] < miny) miny = q[1]; if (q[1] > maxy) maxy = q[1]; }
    return { n: p.n, c: p.c, cx: (minx + maxx) / 2, cy: (miny + maxy) / 2, area: (maxx - minx) * (maxy - miny) };
  }).sort((a, b) => b.area - a.area).slice(0, 34);
  for (const p of items) addLabel({ cls: 'lbl-park', text: p.n, kind: 'park', prio: 320, pos: new THREE.Vector3(px(p.cx), yOf(p.cx, p.cy) + 1.2, pz(p.cy)), maxDist: 430, minDist: 40, cat: 'parks' });
}
labelItems.sort((a, b) => b.prio - a.prio);
// measure
for (const L of labelItems) { L.w = L.el.offsetWidth || 60; L.h = L.el.offsetHeight || 18; }
const layerState = { cityBounds: true, water: true, peaks: true, parks: true, places: true };

// ---------------- view / camera controls ----------------
const view = { target: new THREE.Vector3(0, 2, -6), dist: 640, az: 0.0, el: 0.66 };
const goal = { target: view.target.clone(), dist: view.dist, az: view.az, el: view.el };
const LIM = { distMin: 42, distMax: 1200, elMin: 0.20, elMax: 1.46, x: 330, z: 320 };
function applyCamera() {
  const ce = Math.cos(view.el), se = Math.sin(view.el);
  camera.position.set(view.target.x + view.dist * ce * Math.sin(view.az), view.target.y + view.dist * se, view.target.z + view.dist * ce * Math.cos(view.az));
  camera.lookAt(view.target);
}
function camRight(az) { return new THREE.Vector3(Math.cos(az), 0, -Math.sin(az)); }
function camFwd(az) { return new THREE.Vector3(-Math.sin(az), 0, -Math.cos(az)); }
function clampGoal() {
  goal.dist = clamp(goal.dist, LIM.distMin, LIM.distMax); goal.el = clamp(goal.el, LIM.elMin, LIM.elMax);
  goal.target.x = clamp(goal.target.x, -LIM.x, LIM.x); goal.target.z = clamp(goal.target.z, -LIM.z, LIM.z);
  goal.target.y = clamp(goal.target.y, 0, 46);
}
function panBy(dxPx, dyPx) {
  const k = goal.dist * 0.00125;
  const R = camRight(goal.az), F = camFwd(goal.az);
  goal.target.addScaledVector(R, -dxPx * k);
  goal.target.addScaledVector(F, dyPx * k);
  clampGoal();
}
function rotateBy(dxPx, dyPx) {
  goal.az -= dxPx * 0.0048;
  goal.el = clamp(goal.el + dyPx * 0.0038, LIM.elMin, LIM.elMax);
}
function zoomBy(factor) { goal.dist = clamp(goal.dist * factor, LIM.distMin, LIM.distMax); }

const raycaster = new THREE.Raycaster();
const ndc = new THREE.Vector2();
const pointers = new Map();
let drag = null;
let hoverId = null;
let camDirty = true;

function setPointer(e) { pointers.set(e.pointerId, { x: e.clientX, y: e.clientY }); }
canvas.addEventListener('pointerdown', e => {
  e.preventDefault();
  try { canvas.setPointerCapture(e.pointerId); } catch (err) {}
  setPointer(e);
  layerPop.hidden = true;
  if (pointers.size === 1) {
    const isRotate = (e.button === 2 || e.button === 1);
    drag = { mode: isRotate ? 'rotate' : 'pan', button: e.button, x: e.clientX, y: e.clientY, moved: 0, t: performance.now(), id: e.pointerId };
    canvas.classList.add('dragging');
  } else if (pointers.size === 2) {
    const pts = Array.from(pointers.values());
    drag = { mode: 'pinch', d0: Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y) || 1, mx: (pts[0].x + pts[1].x) / 2, my: (pts[0].y + pts[1].y) / 2, moved: 99 };
  }
});
canvas.addEventListener('pointermove', e => {
  if (pointers.has(e.pointerId)) {
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (drag) {
      if (drag.mode === 'pinch' && pointers.size >= 2) {
        const pts = Array.from(pointers.values());
        const d = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y) || 1;
        const mx = (pts[0].x + pts[1].x) / 2, my = (pts[0].y + pts[1].y) / 2;
        zoomBy(drag.d0 / d);
        panBy(mx - drag.mx, my - drag.my);
        drag.d0 = d; drag.mx = mx; drag.my = my;
        camDirty = true;
      } else if (drag.mode !== 'pinch') {
        const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
        drag.x = e.clientX; drag.y = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy);
        if (drag.mode === 'pan') panBy(dx, dy); else rotateBy(dx, dy);
        camDirty = true;
      }
    }
    return;
  }
  if (e.pointerType === 'mouse') updateHover(e.clientX, e.clientY);
});
function endPointer(e) {
  const wasDrag = drag;
  const had = pointers.has(e.pointerId);
  pointers.delete(e.pointerId);
  try { canvas.releasePointerCapture(e.pointerId); } catch (err) {}
  if (pointers.size === 0) {
    canvas.classList.remove('dragging');
    if (wasDrag && drag && drag.mode !== 'pinch' && drag.moved < 7 && (performance.now() - drag.t) < 600 && drag.button === 0) pickAt(e.clientX, e.clientY);
    drag = null;
  } else if (pointers.size === 1) {
    const p = Array.from(pointers.values())[0]; const id = Array.from(pointers.keys())[0];
    drag = { mode: 'pan', button: 0, x: p.x, y: p.y, moved: 99, t: performance.now(), id };
  }
}
canvas.addEventListener('pointerup', endPointer);
canvas.addEventListener('pointercancel', endPointer);
canvas.addEventListener('pointerleave', () => { if (!drag) { hoverId = null; tooltipEl.classList.remove('show'); updatePinStyles(); } });
canvas.addEventListener('wheel', e => { e.preventDefault(); zoomBy(Math.exp(clamp(e.deltaY, -240, 240) * 0.0012)); camDirty = true; }, { passive: false });
canvas.addEventListener('contextmenu', e => e.preventDefault());

function updateHover(cx, cy) {
  const rect = canvas.getBoundingClientRect();
  ndc.x = ((cx - rect.left) / rect.width) * 2 - 1; ndc.y = -((cy - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(ndc, camera);
  const hits = raycaster.intersectObjects(hitList, false);
  const id = hits.length ? hits[0].object.userData.stationId : null;
  if (id !== hoverId) { hoverId = id; updatePinStyles(); }
  if (id) {
    const s = stationById[id];
    tooltipEl.innerHTML = '<b></b><span></span>';
    tooltipEl.querySelector('b').textContent = String(s.order).padStart(2, '0') + ' · ' + s.name;
    tooltipEl.querySelector('span').textContent = s.city + ' · ' + s.objectKind + (hits.length && hitList.indexOf(hits[0].object) >= 0 ? ' · 点击查看详情' : '');
    tooltipEl.style.left = cx + 'px'; tooltipEl.style.top = cy + 'px';
    tooltipEl.classList.add('show');
    canvas.style.cursor = 'pointer';
  } else { tooltipEl.classList.remove('show'); canvas.style.cursor = 'grab'; }
}
function pickAt(cx, cy) {
  const rect = canvas.getBoundingClientRect();
  ndc.x = ((cx - rect.left) / rect.width) * 2 - 1; ndc.y = -((cy - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(ndc, camera);
  const hits = raycaster.intersectObjects(hitList, false);
  if (hits.length) selectStation(hits[0].object.userData.stationId, { source: 'pin' });
}

// ---------------- state: active / tour / sidebar ----------------
let activeId = null, activeIndex = -1, sidebarOpen = !isMobile(), ready = false;
const tour = { phase: 'idle', index: -1, elapsed: 0, pulse: 0 };
const STEP_MS = 3200;

function updatePinStyles() {
  for (const s of STATIONS) {
    const p = pins[s.id]; const active = s.id === activeId, hover = s.id === hoverId;
    p.column.material.color.set(active ? 0x5fd4f5 : (hover ? 0xffd27d : 0xf3a94b));
    p.head.material.color.set(active ? 0xbdf3ff : (hover ? 0xfff0c9 : 0xffd98d));
    p.ring.material.color.set(active ? 0x7fe6ff : 0xffd27d);
    p.ring.material.opacity = active ? 0.95 : 0.55;
    p.glow.material.color.set(active ? 0x6fd6ff : 0xffbf66);
    const sc = active ? 1.28 : (hover ? 1.22 : 1.0);
    p.head.scale.setScalar(sc);
    p.column.scale.set(active ? 1.12 : 1, 1, active ? 1.12 : 1);
  }
}

function updateListSelection() {
  const items = listEl.querySelectorAll('.st-item');
  for (const it of items) it.classList.toggle('active', it.dataset.id === activeId);
}

function forceHideStale() {}

// ---------------- detail panel ----------------
const photoImg = { el: null };

function appendKV(dl, k, v, mono) {
  dl.appendChild(mk('dt', null, k));
  const dd = mk('dd', mono ? 'mono' : null, v == null ? '—' : String(v));
  dl.appendChild(dd);
}
function renderWelcome() {
  activeId = null; activeIndex = -1;
  detailEl.className = 'welcome';
  detailEl.innerHTML = '';
  const box = mk('div', 'd-welcome');
  box.appendChild(mk('h2', null, '欢迎探索河南'));
  box.appendChild(mk('p', null, '这是一张完全离线的三维地形旅行地图：以真实高程数据雕刻河南地势，叠加真实行政边界、河流湖泊、山峰与公园地名，并标注 20 处代表景点的实景照片与出行参考。'));
  box.appendChild(mk('p', null, '在左侧列表、地图针柱或标签上点击任意站点查看详情；也可以点击右上角“自动导览”，按顺序巡游 20 站。'));
  const kv = mk('div', 'kv');
  [['20', '实景站点'], ['18', '地级市覆盖'], ['342', 'DEM 高程瓦片'], ['342', 'OSM 矢量瓦片']].forEach(([b, s]) => { const d = mk('div'); d.appendChild(mk('b', null, b)); d.appendChild(mk('span', null, s)); kv.appendChild(d); });
  box.appendChild(kv);
  const w = mk('div', 'warnbox');
  w.innerHTML = '<b>许可与精度提示：</b>照片来自 Wikimedia Commons，版权归原作者，页面标注的作者、来源页与许可供核验；若未确认开放许可，公开再利用前须先获得权利人许可。地图坐标与代表点为 WGS-84 近似位置，不用于导航。';
  box.appendChild(w);
  const w2 = mk('div', 'warnbox');
  w2.textContent = '动态信息免责声明：门票、预约、开放时间、交通与演出安排均为参考整理，可能随时调整，请以官方当日公告为准。';
  box.appendChild(w2);
  detailEl.appendChild(box);
}
function renderDetail(s) {
  detailEl.className = '';
  detailEl.innerHTML = '';
  const ph = s.photo || {};
  // photo
  const photo = mk('div', 'd-photo');
  const img = document.createElement('img');
  img.alt = s.name + ' 实景照片';
  img.width = ph.width || 1280; img.height = ph.height || 800;
  img.decoding = 'async';
  img.addEventListener('load', () => img.classList.add('ready'));
  img.src = ph.dataUri || '';
  photo.appendChild(img); photoImg.el = img;
  const cap = mk('div', 'ph-cap');
  cap.appendChild(mk('span', null, '摄影：' + (ph.artist || '未注明')));
  cap.appendChild(mk('span', null, ph.licenseShort || '许可未确认'));
  photo.appendChild(cap);
  const close = mk('button', 'd-close', '×'); close.type = 'button'; close.title = '关闭详情'; close.setAttribute('aria-label', '关闭详情');
  close.addEventListener('click', () => { closeDetail(); });
  photo.appendChild(close);
  detailEl.appendChild(photo);
  const body = mk('div', 'd-body');
  // head
  const head = mk('div', 'd-head');
  head.appendChild(mk('span', 'ord', '第 ' + s.order + ' 站'));
  head.appendChild(mk('h2', null, s.name));
  body.appendChild(head);
  body.appendChild(mk('div', 'd-sub', s.city + (s.district ? ' · ' + s.district : '') + ' · ' + s.objectKind));
  const tags = mk('div', 'd-tags'); (s.tags || []).forEach(t => tags.appendChild(mk('span', null, t))); body.appendChild(tags);
  body.appendChild(mk('p', 'd-summary', s.summary));
  // highlights
  let sec = mk('div', 'd-sec'); let h3 = mk('h3'); h3.appendChild(document.createTextNode('必看亮点')); h3.appendChild(mk('em', null, (s.highlights || []).length + ' 条')); sec.appendChild(h3);
  const ul = mk('ul', 'd-list'); (s.highlights || []).forEach(t => { const li = document.createElement('li'); li.textContent = t; ul.appendChild(li); }); sec.appendChild(ul); body.appendChild(sec);
  // practical
  sec = mk('div', 'd-sec'); h3 = mk('h3'); h3.appendChild(document.createTextNode('实用信息')); h3.appendChild(mk('em', null, '参考 · 以官方当日公告为准')); sec.appendChild(h3);
  const dl = mk('dl', 'd-prac');
  const P = s.practical || {};
  [['门票', P.ticket], ['预约', P.booking], ['开放时间', P.hours], ['交通', P.transport], ['最佳季节', P.bestSeason], ['建议时长', P.duration]].forEach(([k, v]) => { dl.appendChild(mk('dt', null, k)); dl.appendChild(mk('dd', null, v || '—')); });
  sec.appendChild(dl);
  sec.appendChild(mk('p', 'd-note', '说明：票价、预约方式、开放时间与交通均为参考信息，可能随季节、节假日或政策调整，出行前请以景区及主管部门官方当日公告为准。'));
  body.appendChild(sec);
  // tips
  sec = mk('div', 'd-sec'); h3 = mk('h3'); h3.appendChild(document.createTextNode('亲测贴士')); h3.appendChild(mk('em', null, (s.tips || []).length + ' 条')); sec.appendChild(h3);
  const ul2 = mk('ul', 'd-list tips'); (s.tips || []).forEach(t => { const li = document.createElement('li'); li.textContent = t; ul2.appendChild(li); }); sec.appendChild(ul2); body.appendChild(sec);
  // representative point
  sec = mk('div', 'd-sec'); h3 = mk('h3'); h3.appendChild(document.createTextNode('代表点与精度')); sec.appendChild(h3);
  const kv = mk('dl', 'd-kv');
  appendKV(kv, '点位类型', s.objectKind + (s.objectKindNote ? '：' + s.objectKindNote : ''));
  appendKV(kv, 'WGS-84', s.lon.toFixed(5) + '°E, ' + s.lat.toFixed(5) + '°N');
  appendKV(kv, '坐标来源', s.coordSource);
  appendKV(kv, '精度说明', s.precision + (s.coordNotes ? ' ' + s.coordNotes : ''));
  appendKV(kv, 'DEM 采样', s.elevM !== undefined && s.elevM !== null ? '约 ' + Math.round(s.elevM) + ' 米（Mapzen Terrarium 网格中值）' : '—');
  sec.appendChild(kv); body.appendChild(sec);
  // photo provenance & license
  sec = mk('div', 'd-sec'); h3 = mk('h3'); h3.appendChild(document.createTextNode('照片来源与许可')); sec.appendChild(h3);
  const kv2 = mk('dl', 'd-kv');
  appendKV(kv2, '作者', ph.artist || '未注明');
  appendKV(kv2, '文件', ph.fileName || '—');
  appendKV(kv2, '来源页', ph.descriptionUrl || '—', true);
  appendKV(kv2, '原始文件', ph.originalUrl || '—', true);
  appendKV(kv2, '许可', (ph.licenseShort || '未确认') + (ph.licenseStatus === 'open-confirmed' ? '（Commons 页面标注的开放许可）' : '（按 Commons 页面记录，再利用前请复核）'));
  appendKV(kv2, '核验', ph.checked ? '已核验：' + (ph.checkedNote || '画面/地点/元数据') : '未完成视觉核验');
  appendKV(kv2, '下载', ph.sourceNote || '—');
  sec.appendChild(kv2);
  const lw = mk('div', 'warnbox' + (ph.licenseWarning ? ' red' : ''));
  lw.textContent = ph.licenseWarning ? (ph.licenseWarning + '。' + (ph.licenseNote || '') + ' 许可信息请在 Wikimedia Commons 文件页复核。') : (ph.licenseNote || '许可提示：以上许可信息来自 Wikimedia Commons 文件页；核验仅代表画面、地点与元数据一致性，不等于公开分发授权，再利用请署名并遵守许可条款。');
  sec.appendChild(lw);
  const dw = mk('div', 'warnbox'); dw.textContent = '动态信息免责声明：门票、预约、开放时间、交通与最佳季节为参考整理，可能随时调整，请以官方当日公告为准。';
  sec.appendChild(dw);
  body.appendChild(sec);
  // sources
  sec = mk('div', 'd-sec'); h3 = mk('h3'); h3.appendChild(document.createTextNode('事实参考来源')); sec.appendChild(h3);
  const ul3 = mk('ul', 'd-src');
  (s.sources || []).forEach(src => { const li = document.createElement('li'); li.appendChild(document.createTextNode(src.title + ' — ')); const sp = mk('span', 'url', src.url); li.appendChild(sp); ul3.appendChild(li); });
  (s.facts || []).forEach(f => { const li = document.createElement('li'); li.textContent = f.claim + '（来源：' + f.source + '）'; ul3.appendChild(li); });
  sec.appendChild(ul3); body.appendChild(sec);
  detailEl.appendChild(body);
  detailEl.scrollTop = 0;
}
function closeDetail() {
  if (tour.phase === 'playing') { tour.phase = 'paused'; updateTourUI(); }
  renderWelcome(); updateListSelection(); updatePinStyles();
  if (!isMobile()) { sidebarEl.classList.toggle('collapsed', !sidebarOpen); legendEl.classList.toggle('shift', !sidebarOpen); }
}

// ---------------- selection & camera focus ----------------
function freeArea() {
  const W = window.innerWidth, H = window.innerHeight;
  const detailVisible = !!activeId;
  let left = 0, right = W, top = 56, bottom = H;
  if (W > 900) {
    if (sidebarOpen) left = 316;
    if (detailVisible) right = W - 416;
  } else {
    if (detailVisible) { const dh = Math.min(H * 0.58, detailEl.offsetHeight || 320) + 8; bottom = H - dh; }
  }
  return { dxPx: (left + right) / 2 - W / 2, dyPx: (top + bottom) / 2 - H / 2 };
}
function flyToStation(s, dist) {
  const [x, z] = xz(s.lon, s.lat);
  const baseY = yOf(s.lon, s.lat);
  const d = dist || 235, el = 0.50, az = -0.36;
  const R = camRight(az), F = camFwd(az);
  const worldPerPx = 2 * d * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / Math.max(320, window.innerHeight);
  const off = freeArea();
  const t = new THREE.Vector3(x, baseY + 11, z);
  t.addScaledVector(R, -off.dxPx * worldPerPx);
  t.addScaledVector(F, off.dyPx * worldPerPx / Math.sin(el));
  goal.target.copy(t); goal.dist = d; goal.az = az; goal.el = el; clampGoal(); camDirty = true;
}
function selectStation(id, opts) {
  opts = opts || {};
  const s = stationById[id]; if (!s) return;
  activeId = id; activeIndex = s.order - 1;
  if (opts.source !== 'tour' && tour.phase === 'playing') { tour.phase = 'paused'; tour.index = activeIndex; tour.elapsed = 0; updateTourUI(); }
  renderDetail(s); updateListSelection(); updatePinStyles();
  if (opts.focus !== false) flyToStation(s);
}
function activateTourIndex(i) {
  tour.index = i; tour.elapsed = 0;
  selectStation(STATIONS[i].id, { source: 'tour', focus: true });
  updateTourUI();
}
function updateTourUI() {
  const ph = tour.phase, n = STATIONS.length;
  tourbarEl.classList.toggle('show', ph !== 'idle');
  tourbarEl.classList.toggle('done', ph === 'done');
  tourbarEl.classList.toggle('paused', ph === 'paused');
  if (ph === 'idle') tourTextEl.textContent = '自动导览待命';
  else if (ph === 'playing') tourTextEl.textContent = '自动导览中 · 第 ' + (tour.index + 1) + ' / ' + n + ' 站 · 每站 ' + (STEP_MS / 1000) + ' 秒';
  else if (ph === 'paused') tourTextEl.textContent = '已暂停 · 第 ' + (tour.index + 1) + ' / ' + n + ' 站';
  else tourTextEl.textContent = '导览完成 · 已停留第 ' + (tour.index + 1) + ' / ' + n + ' 站（不再循环）';
  const ico = btnTour.querySelector('.ico'), lab = btnTour.querySelector('.btn-label');
  if (ph === 'playing') { ico.textContent = '⏸'; lab.textContent = '暂停'; btnTour.classList.remove('paused'); }
  else if (ph === 'paused') { ico.textContent = '▶'; lab.textContent = '继续'; btnTour.classList.add('paused'); }
  else if (ph === 'done') { ico.textContent = '↻'; lab.textContent = '重新导览'; btnTour.classList.add('paused'); }
  else { ico.textContent = '▶'; lab.textContent = '自动导览'; btnTour.classList.remove('paused'); }
}
function tourPlayToggle() {
  if (tour.phase === 'playing') { tour.phase = 'paused'; updateTourUI(); return; }
  if (tour.phase === 'paused' && tour.index >= 0) { tour.phase = 'playing'; updateTourUI(); return; }
  // idle or done -> (re)start from station 1
  tour.phase = 'playing'; tour.index = 0; tour.elapsed = 0; tour.pulse = 0;
  selectStation(STATIONS[0].id, { source: 'tour', focus: true });
  updateTourUI();
}
function tourNext() {
  const last = STATIONS.length - 1;
  if (tour.index < 0) { tour.phase = 'paused'; tour.index = 0; activateTourIndex(0); return; }
  if (tour.index >= last) { tour.phase = 'done'; updateTourUI(); return; }
  const wasPlaying = tour.phase === 'playing';
  if (!wasPlaying) tour.phase = 'paused';
  activateTourIndex(tour.index + 1);
  if (tour.phase === 'playing') tour.elapsed = 0;
}

// ---------------- UI wiring ----------------
STATIONS.forEach(s => {
  const li = mk('li');
  const b = mk('button', 'st-item'); b.type = 'button'; b.dataset.id = s.id;
  b.appendChild(mk('span', 'num', String(s.order).padStart(2, '0')));
  const txt = mk('span', 'txt'); txt.appendChild(mk('span', 'nm', s.name)); txt.appendChild(mk('span', 'meta', s.city + ' · ' + s.district + ' · ' + s.subtitle));
  b.appendChild(txt); b.appendChild(mk('span', 'kind', s.kindShort || s.objectKind.split('/')[0]));
  b.addEventListener('click', () => { selectStation(s.id, { source: 'list', focus: true }); if (isMobile()) setSidebar(false); });
  li.appendChild(b); listEl.appendChild(li);
});
function setSidebar(open) {
  sidebarOpen = open;
  sidebarEl.classList.toggle('collapsed', !open);
  legendEl.classList.toggle('shift', !open || isMobile());
}
btnSidebar.addEventListener('click', () => setSidebar(!sidebarOpen));
btnCollapse.addEventListener('click', () => setSidebar(false));
btnTour.addEventListener('click', tourPlayToggle);
btnNext.addEventListener('click', tourNext);
btnLayers.addEventListener('click', e => { e.stopPropagation(); layerPop.hidden = !layerPop.hidden; });
document.addEventListener('click', e => { if (!layerPop.hidden && !layerPop.contains(e.target) && e.target !== btnLayers) layerPop.hidden = true; });
layerPop.querySelectorAll('input[data-layer]').forEach(inp => {
  inp.addEventListener('change', () => {
    const k = inp.dataset.layer; layerState[k] = inp.checked;
    if (k === 'cityBounds') cityGroup.visible = inp.checked;
    if (k === 'water') waterGroup.visible = inp.checked;
    if (k === 'peaks') labelItems.forEach(L => { if (L.cat === 'peaks') L.blocked = !inp.checked; });
    if (k === 'parks') { parkGroup.visible = inp.checked; labelItems.forEach(L => { if (L.cat === 'parks') L.blocked = !inp.checked; }); }
    if (k === 'places') labelItems.forEach(L => { if (L.cat === 'places') L.blocked = !inp.checked; });
    camDirty = true;
  });
});
function toast(msg) { toastEl.textContent = msg; toastEl.classList.add('show'); clearTimeout(toast._t); toast._t = setTimeout(() => toastEl.classList.remove('show'), 1800); }

// ---------------- resize ----------------
function resize() {
  const w = window.innerWidth, h = window.innerHeight;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(w, h, false);
  camera.aspect = w / Math.max(1, h); camera.updateProjectionMatrix();
  camDirty = true;
}
window.addEventListener('resize', () => { resize(); if (window.innerWidth > 900 && !sidebarEl.dataset.userToggled) setSidebar(true); });

// ---------------- labels update ----------------
const tmpV = new THREE.Vector3();
const placedRects = [];
function hideLabel(L) { if (L.shown) { L.el.classList.remove('show'); L.shown = false; } }
function showLabel(L, x, y) {
  L.el.style.transform = 'translate3d(' + x + 'px,' + y + 'px,0)';
  if (!L.shown) { L.el.classList.add('show'); L.shown = true; }
  if (L.kind === 'station') {
    L.el.classList.toggle('active', L.stationId === activeId);
    L.el.classList.toggle('hover', L.stationId === hoverId);
  }
}
function updateLabels() {
  const W = window.innerWidth, H = window.innerHeight;
  const dist = camera.position.distanceTo(view.target);
  placedRects.length = 0;
  for (const L of labelItems) {
    if (L.blocked) { hideLabel(L); continue; }
    if (L.minDist && dist < L.minDist) { hideLabel(L); continue; }
    if (L.maxDist && dist > L.maxDist) { hideLabel(L); continue; }
    tmpV.copy(L.pos).project(camera);
    if (tmpV.z > 1 || tmpV.z < -1) { hideLabel(L); continue; }
    const sx = (tmpV.x * 0.5 + 0.5) * W, sy = (-tmpV.y * 0.5 + 0.5) * H;
    if (sx < -90 || sx > W + 90 || sy < -40 || sy > H + 40) { hideLabel(L); continue; }
    const w = L.w, h = L.h;
    const r0 = sx - w / 2 - 3, r1 = sy - h - 3, r2 = sx + w / 2 + 3, r3 = sy + 3;
    let collides = false;
    for (let i = 0; i < placedRects.length; i += 4) {
      if (r0 < placedRects[i + 2] && r2 > placedRects[i] && r1 < placedRects[i + 3] && r3 > placedRects[i + 1]) { collides = true; break; }
    }
    if (collides && L.kind !== 'station') { hideLabel(L); continue; }
    placedRects.push(r0, r1, r2, r3);
    showLabel(L, Math.round(sx - w / 2), Math.round(sy - h));
  }
}

// ---------------- main loop ----------------
let lastT = performance.now();
let frames = 0;
function frame(now) {
  const dt = Math.min(60, now - lastT); lastT = now;
  // easing toward goal; once inside the settled tolerance snap exactly so a paused frame is pixel-stable
  const nearGoal = Math.abs(view.dist - goal.dist) < 0.25 && view.target.distanceTo(goal.target) < 0.35 && Math.abs(view.az - goal.az) < 0.002 && Math.abs(view.el - goal.el) < 0.0025;
  if (nearGoal) {
    view.target.copy(goal.target);
    view.dist = goal.dist; view.az = goal.az; view.el = goal.el;
  } else {
    const k = 1 - Math.pow(0.001, dt / 1000);
    view.target.lerp(goal.target, k);
    view.dist += (goal.dist - view.dist) * k;
    view.az += (goal.az - view.az) * k;
    view.el += (goal.el - view.el) * k;
  }
  // tour timing
  if (tour.phase === 'playing') {
    tour.elapsed += dt; tour.pulse += dt;
    if (tour.elapsed >= STEP_MS) {
      if (tour.index >= STATIONS.length - 1) { tour.phase = 'done'; tour.elapsed = 0; updateTourUI(); }
      else activateTourIndex(tour.index + 1);
    }
    const activePin = pins[activeId];
    if (activePin) {
      const s = 1.28 + Math.sin(tour.pulse / 180) * 0.12;
      activePin.head.scale.setScalar(s);
      activePin.glow.scale.setScalar(16 + Math.sin(tour.pulse / 180) * 3.2);
    }
  } else if (tour.phase === 'paused' || tour.phase === 'done') {
    const activePin = pins[activeId];
    if (activePin) { activePin.head.scale.setScalar(1.28); activePin.glow.scale.set(16, 16, 1); }
  }
  applyCamera();
  renderer.render(scene, camera);
  updateLabels();
  frames++;
  requestAnimationFrame(frame);
}

// ---------------- public read-only / camera-only API (for automated checks) ----------------
window.__henanMap = {
  version: '1.0',
  getState() {
    return {
      ready, activeId, activeIndex, sidebarOpen, hoverId, frames,
      detailOpen: !!activeId && detailEl.className !== 'welcome',
      detailHasWelcome: detailEl.className === 'welcome',
      tourPhase: tour.phase, tourIndex: tour.index, tourElapsed: Math.round(tour.elapsed), tourStepMs: STEP_MS,
      camera: { x: view.target.x, y: view.target.y, z: view.target.z, dist: view.dist, az: view.az, el: view.el, px: camera.position.x, py: camera.position.y, pz: camera.position.z, settled: this.cameraSettled() },
      goal: { x: goal.target.x, z: goal.target.z, dist: goal.dist, az: goal.az, el: goal.el },
      layers: Object.assign({}, layerState),
      viewport: { w: window.innerWidth, h: window.innerHeight, dpr: window.devicePixelRatio || 1 },
      counts: { stations: STATIONS.length, labels: labelItems.length, terrain: DATA._terrainStats, water: DATA._waterStats, waterway: DATA._waterwayStats, parks: DATA._parkStats }
    };
  },
  cameraSettled() {
    return Math.abs(view.dist - goal.dist) < 0.25 && view.target.distanceTo(goal.target) < 0.35 && Math.abs(view.az - goal.az) < 0.002 && Math.abs(view.el - goal.el) < 0.0025;
  },
  pinsScreen() {
    const w = window.innerWidth, h = window.innerHeight;
    return STATIONS.map(s => {
      tmpV.copy(pins[s.id].headPos).project(camera);
      const x = (tmpV.x * 0.5 + 0.5) * w, y = (-tmpV.y * 0.5 + 0.5) * h;
      let topEl = null; let covered = true;
      if (tmpV.z < 1 && x >= 0 && y >= 0 && x <= w && y <= h) {
        const e = document.elementFromPoint(x, y);
        topEl = e ? (e.id || e.className || e.tagName) : null; covered = !(e === canvas);
      }
      return { id: s.id, x, y, z: tmpV.z, inView: tmpV.z < 1 && x >= 0 && y >= 0 && x <= w && y <= h, covered, topEl };
    });
  },
  // camera-only helper: lets a test legally reposition the view without selecting a station
  setCamera(o) {
    o = o || {};
    if (o.dist != null) goal.dist = clamp(Number(o.dist), LIM.distMin, LIM.distMax);
    if (o.az != null) goal.az = Number(o.az);
    if (o.el != null) goal.el = clamp(Number(o.el), LIM.elMin, LIM.elMax);
    if (o.x != null) goal.target.x = clamp(Number(o.x), -LIM.x, LIM.x);
    if (o.z != null) goal.target.z = clamp(Number(o.z), -LIM.z, LIM.z);
    if (o.snap) { view.dist = goal.dist; view.az = goal.az; view.el = goal.el; view.target.copy(goal.target); camDirty = true; }
  },
  // obfuscated check helper for pixel-diff tests: returns whether anything time-animated is active
  isAnimating() { return tour.phase === 'playing' || !this.cameraSettled(); }
};

// ---------------- boot ----------------
renderWelcome();
updatePinStyles();
resize();
if (isMobile()) setSidebar(false); else setSidebar(true);
updateTourUI();
// first camera snap
view.target.copy(goal.target);
applyCamera();
window.addEventListener('resize', () => { camDirty = true; });
requestAnimationFrame(frame);
// hide loading after two rendered frames
requestAnimationFrame(() => requestAnimationFrame(() => {
  loadingEl.classList.add('hide'); ready = true;
  setTimeout(() => { if (loadingEl.parentNode) loadingEl.parentNode.removeChild(loadingEl); }, 700);
}));
