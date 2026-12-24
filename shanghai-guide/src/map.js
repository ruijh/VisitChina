// 场景、底图图层、建筑、图钉与标签
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { LineSegments2 } from 'three/examples/jsm/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/examples/jsm/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';
import { BASEMAP } from './data/basemap.js';

export const TIERS = {
  1: { name: '地标必游', short: '地标', color: 0xffc94d, css: '#ffc94d', height: 3.4, head: 0.34 },
  2: { name: '经典推荐', short: '经典', color: 0x4cc9ff, css: '#4cc9ff', height: 2.3, head: 0.26 },
  3: { name: '特色探索', short: '特色', color: 0xff7eb6, css: '#ff7eb6', height: 1.5, head: 0.2 }
};

const K = 0.01; // 底图整数坐标 -> 千米
export const LAND_TOP = 0;
const LAYER_Y = { border: 0.012, road: 0.02, river: 0.034, lake: 0.03, creek: 0.03, metro: 0.05, ring: 0.07, text: 0.09 };

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function pointInRing(x, z, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i][0], zi = ring[i][1], xj = ring[j][0], zj = ring[j][1];
    if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}
function bboxOf(ring) {
  let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
  for (const [x, z] of ring) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (z < z0) z0 = z; if (z > z1) z1 = z; }
  return [x0, z0, x1, z1];
}
function inBBox(x, z, b) { return x >= b[0] && x <= b[2] && z >= b[1] && z <= b[3]; }

function ribbonGeometry(L, R, y) {
  const n = L.length;
  const pos = new Float32Array(n * 6);
  for (let i = 0; i < n; i++) {
    pos[i * 6] = L[i][0] * K; pos[i * 6 + 1] = y; pos[i * 6 + 2] = L[i][1] * K;
    pos[i * 6 + 3] = R[i][0] * K; pos[i * 6 + 4] = y; pos[i * 6 + 5] = R[i][1] * K;
  }
  const idx = [];
  for (let i = 0; i < n - 1; i++) { const a = i * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  // 保证法线朝上
  const ax = pos[3] - pos[0], az = pos[5] - pos[2], bx = pos[6] - pos[0], bz = pos[8] - pos[2];
  const ny = az * bx - ax * bz;
  if (ny < 0) for (let i = 0; i < idx.length; i += 3) { const t = idx[i + 1]; idx[i + 1] = idx[i + 2]; idx[i + 2] = t; }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.userData = { idx };
  g.computeVertexNormals();
  return g;
}

function fatLines(polylines, { color, width, opacity = 1, y }) {
  const arr = [];
  for (const line of polylines) {
    for (let i = 0; i < line.length - 1; i++) {
      arr.push(line[i][0] * K, y, line[i][1] * K, line[i + 1][0] * K, y, line[i + 1][1] * K);
    }
  }
  const g = new LineSegmentsGeometry();
  g.setPositions(arr);
  const m = new LineMaterial({ color, linewidth: width, transparent: true, opacity, depthWrite: false });
  const l = new LineSegments2(g, m);
  l.computeLineDistances();
  l.frustumCulled = false;
  return l;
}

function textTexture(text, { size = 64, color = '#ffffff', weight = 700, spacing = 0, stroke = 'rgba(4,10,24,0.85)' } = {}) {
  const c = document.createElement('canvas');
  const ctx = c.getContext('2d');
  const font = weight + ' ' + size + 'px "PingFang SC","Microsoft YaHei","Noto Sans SC",sans-serif';
  ctx.font = font;
  const chars = Array.from(text);
  const widths = chars.map((ch) => ctx.measureText(ch).width + spacing);
  const w = Math.ceil(widths.reduce((a, b) => a + b, 0)) + 24;
  const h = Math.ceil(size * 1.5);
  c.width = w; c.height = h;
  ctx.font = font; ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  let x = 12;
  chars.forEach((ch, i) => {
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = size * 0.16; ctx.strokeText(ch, x, h / 2); }
    ctx.fillStyle = color; ctx.fillText(ch, x, h / 2);
    x += widths[i];
  });
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return { tex: t, aspect: w / h };
}

function haloTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(128, 128, 0, 128, 128, 128);
  g.addColorStop(0, 'rgba(255,255,255,0.95)');
  g.addColorStop(0.14, 'rgba(255,255,255,0.5)');
  g.addColorStop(0.4, 'rgba(255,255,255,0.13)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 256, 256);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
function beamTexture() {
  const c = document.createElement('canvas');
  c.width = 8; c.height = 256;
  const ctx = c.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0, 'rgba(255,255,255,0)');
  g.addColorStop(0.55, 'rgba(255,255,255,0.35)');
  g.addColorStop(1, 'rgba(255,255,255,0.95)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 8, 256);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
function skyTexture() {
  const c = document.createElement('canvas');
  c.width = 4; c.height = 512;
  const ctx = c.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 0, 512);
  g.addColorStop(0, '#060a18');
  g.addColorStop(0.45, '#0d1731');
  g.addColorStop(0.8, '#17284c');
  g.addColorStop(1, '#1d3159');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 4, 512);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export function createMap(canvas, labelRoot, attractions) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  // 软件光栅器（无 GPU 时浏览器退回）像素比降到 1，避免 SwiftShader 下卡成幻灯片
  const gl = renderer.getContext();
  const dbgInfo = gl.getExtension('WEBGL_debug_renderer_info');
  const gpuName = dbgInfo ? String(gl.getParameter(dbgInfo.UNMASKED_RENDERER_WEBGL)) : '';
  const soft = /swiftshader|llvmpipe|software|basic render/i.test(gpuName);
  const pixelRatio = () => Math.min(window.devicePixelRatio || 1, soft ? 1 : 2);
  renderer.setPixelRatio(pixelRatio());
  const scene = new THREE.Scene();
  scene.background = skyTexture();
  scene.fog = new THREE.Fog(0x13213f, 150, 560);

  const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 2000);
  camera.position.set(-6, 96, 104);

  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.09;
  controls.screenSpacePanning = false;
  controls.minDistance = 2.2;
  controls.maxDistance = 330;
  controls.maxPolarAngle = 1.34;
  controls.minPolarAngle = 0.12;
  controls.zoomToCursor = true;
  controls.mouseButtons = { LEFT: THREE.MOUSE.PAN, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.ROTATE };
  controls.touches = { ONE: THREE.TOUCH.PAN, TWO: THREE.TOUCH.DOLLY_ROTATE };
  controls.target.set(0.5, 0, 1.5);
  controls.autoRotateSpeed = 0.7;

  scene.add(new THREE.HemisphereLight(0xcfe0ff, 0x0a1022, 0.95));
  const sun = new THREE.DirectionalLight(0xfff0d8, 1.35);
  sun.position.set(-60, 90, -40);
  scene.add(sun);
  const fill = new THREE.DirectionalLight(0x7fb2ff, 0.32);
  fill.position.set(50, 40, 70);
  scene.add(fill);

  // ---------- 海面 ----------
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(1400, 1400), new THREE.MeshStandardMaterial({ color: 0x0e2a4e, roughness: 0.55, metalness: 0.1, emissive: 0x071a34, emissiveIntensity: 0.7 }));
  sea.rotation.x = -Math.PI / 2;
  sea.position.y = -0.26;
  scene.add(sea);

  // ---------- 陆地 ----------
  const landGroup = new THREE.Group();
  scene.add(landGroup);
  const landTex = (() => {
    const c = document.createElement('canvas');
    c.width = c.height = 512;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#8a97b8'; ctx.fillRect(0, 0, 512, 512);
    const g = ctx.createRadialGradient(256, 256, 0, 256, 256, 256);
    g.addColorStop(0, '#ffffff'); g.addColorStop(0.16, '#e6ecf9'); g.addColorStop(0.42, '#b4c0dc'); g.addColorStop(1, '#8a97b8');
    ctx.fillStyle = g; ctx.fillRect(0, 0, 512, 512);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  })();
  const landRings = [];
  const sideMat = new THREE.MeshStandardMaterial({ color: 0x0f1c36, roughness: 0.9 });
  BASEMAP.districts.forEach((d, i) => {
    const shapes = d.rings.map((ring) => {
      const s = new THREE.Shape();
      ring.forEach(([x, z], k) => (k ? s.lineTo(x * K, -z * K) : s.moveTo(x * K, -z * K)));
      s.closePath();
      return s;
    });
    const geo = new THREE.ExtrudeGeometry(shapes, { depth: 0.35, bevelEnabled: false, curveSegments: 1 });
    geo.rotateX(-Math.PI / 2);
    geo.translate(0, -0.35, 0);
    { // 以世界坐标生成 UV，叠加「城区更亮」的径向渐变
      const pa = geo.attributes.position, uv = geo.attributes.uv;
      for (let k = 0; k < pa.count; k++) uv.setXY(k, pa.getX(k) / 190 + 0.5, 0.5 - pa.getZ(k) / 190);
      uv.needsUpdate = true;
    }
    const dist = Math.hypot(d.center[0], d.center[1]);
    const light = THREE.MathUtils.clamp(0.27 - dist * 0.0011, 0.19, 0.27) + ((i * 37) % 5) * 0.007;
    const capMat = new THREE.MeshStandardMaterial({ color: new THREE.Color().setHSL(0.612 + (i % 3) * 0.007, 0.44, light), roughness: 0.92, metalness: 0.02, map: landTex });
    const mesh = new THREE.Mesh(geo, [capMat, sideMat]);
    landGroup.add(mesh);
    for (const ring of d.rings) landRings.push({ ring, bbox: bboxOf(ring) });
  });

  // ---------- 水系 ----------
  const waterMat = new THREE.MeshStandardMaterial({ color: 0x2f8fd6, emissive: 0x0f4f86, emissiveIntensity: 0.75, roughness: 0.3, metalness: 0.15, side: THREE.DoubleSide });
  const riverPoly = BASEMAP.river.L.concat(BASEMAP.river.R.slice().reverse());
  const riverBBox = bboxOf(riverPoly);
  // 河道放在更深的水平面上，由实体岸线遮挡，避免与陆地顶面 z-fighting
  const riverY = -0.055;
  const river = new THREE.Mesh(ribbonGeometry(BASEMAP.river.L, BASEMAP.river.R, riverY), waterMat);
  scene.add(river);
  const creekPoly = BASEMAP.suzhou.L.concat(BASEMAP.suzhou.R.slice().reverse());
  const creekBBox = bboxOf(creekPoly);
  const creek = new THREE.Mesh(ribbonGeometry(BASEMAP.suzhou.L, BASEMAP.suzhou.R, riverY + 0.004), waterMat);
  scene.add(creek);
  const lakePolys = [];
  for (const l of BASEMAP.lakes) {
    const s = new THREE.Shape();
    l.ring.forEach(([x, z], k) => (k ? s.lineTo(x * K, -z * K) : s.moveTo(x * K, -z * K)));
    s.closePath();
    const g = new THREE.ShapeGeometry(s);
    g.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(g, waterMat);
    m.position.y = LAYER_Y.lake;
    scene.add(m);
    lakePolys.push({ ring: l.ring, bbox: bboxOf(l.ring) });
  }

  // ---------- 线状图层 ----------
  const borderLines = fatLines(BASEMAP.districts.flatMap((d) => d.rings.map((r) => r.concat([r[0]]))), { color: 0x6f95d6, width: 1, opacity: 0.42, y: LAYER_Y.border });
  scene.add(borderLines);
  const roadGroup = new THREE.Group();
  roadGroup.add(fatLines(BASEMAP.roads.primary, { color: 0x5671a8, width: 1, opacity: 0.34, y: LAYER_Y.road }));
  roadGroup.add(fatLines(BASEMAP.roads.trunk, { color: 0x6a88c2, width: 1.2, opacity: 0.4, y: LAYER_Y.road + 0.004 }));
  roadGroup.add(fatLines(BASEMAP.roads.motorway, { color: 0x86a4dc, width: 1.5, opacity: 0.42, y: LAYER_Y.road + 0.008 }));
  scene.add(roadGroup);
  const metroGroup = new THREE.Group();
  for (const m of BASEMAP.metro) metroGroup.add(fatLines(m.lines, { color: new THREE.Color(m.colour).getHex(), width: 2.1, opacity: 0.9, y: LAYER_Y.metro }));
  metroGroup.visible = false;
  scene.add(metroGroup);

  // ---------- 建筑 ----------
  const isWater = (x, z) => {
    const X = x * 100, Z = z * 100;
    if (inBBox(X, Z, riverBBox) && pointInRing(X, Z, riverPoly)) return true;
    if (inBBox(X, Z, creekBBox) && pointInRing(X, Z, creekPoly)) return true;
    for (const l of lakePolys) if (inBBox(X, Z, l.bbox) && pointInRing(X, Z, l.ring)) return true;
    return false;
  };
  const isLand = (x, z) => {
    const X = x * 100, Z = z * 100;
    for (const l of landRings) if (inBBox(X, Z, l.bbox) && pointInRing(X, Z, l.ring)) return true;
    return false;
  };
  const centers = [
    [0.35, -0.04, 3.0, 1.0], [2.84, -1.07, 1.15, 1.35], [-2.29, 0.69, 1.7, 0.9], [-3.05, 4.09, 1.7, 0.85],
    [-4.76, 1.33, 1.4, 0.7], [3.81, -7.74, 1.8, 0.75], [0.95, -3.87, 1.9, 0.6], [7.6, 1.66, 1.6, 0.5],
    [1.9, 4.87, 1.7, 0.55], [-14.3, 3.98, 2.4, 0.42], [12.4, 3.3, 2.0, 0.4], [-8.6, 13.3, 2.6, 0.36],
    [-5.7, -6.6, 2.6, 0.34], [4.8, 9.95, 2.2, 0.36], [-4.76, -0.33, 2.0, 0.55], [-9.5, -1.5, 2.4, 0.35]
  ];
  const density = (x, z) => {
    let d = 0;
    for (const [cx, cz, r, w] of centers) { const q = ((x - cx) ** 2 + (z - cz) ** 2) / (2 * r * r); if (q < 9) d += w * Math.exp(-q); }
    return d;
  };
  const rnd = mulberry32(20261219);
  const landmarkSpots = attractions.filter((a) => a.landmark).map((a) => [a.x, a.z]);
  landmarkSpots.push([3.34, -0.44]); // 金茂大厦
  const bGeo = new THREE.BoxGeometry(1, 1, 1);
  bGeo.translate(0, 0.5, 0);
  const bMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.7, metalness: 0.08 });
  bMat.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n\ttotalEmissiveRadiance += vColor.rgb * 0.16;'); };
  const cells = [];
  const STEP = 0.25;
  for (let x = -17; x <= 16; x += STEP) {
    for (let z = -11; z <= 15; z += STEP) {
      const d = density(x, z);
      if (rnd() > Math.min(0.8, d * 0.85)) continue;
      const jx = x + (rnd() - 0.5) * 0.06, jz = z + (rnd() - 0.5) * 0.06;
      if (!isLand(jx, jz) || isWater(jx, jz)) continue;
      if (landmarkSpots.some(([lx, lz]) => Math.hypot(jx - lx, jz - lz) < 0.36)) continue;
      const w = 0.08 + rnd() * 0.09, dp = 0.08 + rnd() * 0.09;
      let h = 0.035 + Math.pow(Math.min(d, 1.6), 1.15) * (0.05 + rnd() * 0.2);
      if (rnd() > 0.985) h += 0.2;
      const lz = Math.hypot(jx - 2.84, jz + 1.07);
      if (lz < 1.3) h += (1.3 - lz) * (0.12 + rnd() * 0.3);
      h = Math.min(h, 0.72);
      cells.push([jx, jz, w, dp, h, rnd()]);
    }
  }
  const buildings = new THREE.InstancedMesh(bGeo, bMat, cells.length);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), v3 = new THREE.Vector3(), s3 = new THREE.Vector3(), col = new THREE.Color();
  const cLow = new THREE.Color(0x3d578c), cHigh = new THREE.Color(0xd4e4ff);
  cells.forEach(([x, z, w, d, h, r], i) => {
    m4.compose(v3.set(x, 0, z), q, s3.set(w, h, d));
    buildings.setMatrixAt(i, m4);
    col.copy(cLow).lerp(cHigh, THREE.MathUtils.clamp(h / 1.1, 0, 1) * 0.85 + r * 0.12);
    buildings.setColorAt(i, col);
  });
  buildings.instanceMatrix.needsUpdate = true;
  if (buildings.instanceColor) buildings.instanceColor.needsUpdate = true;
  buildings.frustumCulled = false;
  scene.add(buildings);

  // ---------- 地标塔楼（陆家嘴） ----------
  const landmarkGroup = new THREE.Group();
  const towerMat = new THREE.MeshStandardMaterial({ color: 0x9fc3ff, emissive: 0x3b6fd0, emissiveIntensity: 0.45, roughness: 0.35, metalness: 0.35, flatShading: true });
  const pearlMat = new THREE.MeshStandardMaterial({ color: 0xff9fc0, emissive: 0xd0407a, emissiveIntensity: 0.5, roughness: 0.35, metalness: 0.3 });
  for (const a of attractions) {
    if (!a.landmark) continue;
    const g = new THREE.Group();
    g.position.set(a.x, 0, a.z);
    if (a.landmark === 'pearl') {
      const col1 = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.06, 1.0, 12), towerMat); col1.position.y = 0.5; g.add(col1);
      const s1 = new THREE.Mesh(new THREE.SphereGeometry(0.15, 20, 14), pearlMat); s1.position.y = 0.3; g.add(s1);
      const s2 = new THREE.Mesh(new THREE.SphereGeometry(0.11, 20, 14), pearlMat); s2.position.y = 0.72; g.add(s2);
      const s3 = new THREE.Mesh(new THREE.SphereGeometry(0.06, 16, 12), pearlMat); s3.position.y = 1.0; g.add(s3);
      const sp = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.016, 0.3, 8), towerMat); sp.position.y = 1.18; g.add(sp);
    } else if (a.landmark === 'tower') {
      const tg = new THREE.CylinderGeometry(0.055, 0.14, 1.25, 20, 8);
      const p = tg.attributes.position;
      for (let i = 0; i < p.count; i++) { const y = p.getY(i) + 0.625; const tw = (y / 1.25) * 1.9; const x = p.getX(i), z = p.getZ(i); p.setX(i, x * Math.cos(tw) - z * Math.sin(tw)); p.setZ(i, x * Math.sin(tw) + z * Math.cos(tw)); }
      tg.computeVertexNormals();
      const t = new THREE.Mesh(tg, towerMat); t.position.y = 0.625; g.add(t);
    } else if (a.landmark === 'swfc') {
      const body = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.92, 0.13), towerMat); body.position.y = 0.46; g.add(body);
      const hole = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.13, 0.16), new THREE.MeshStandardMaterial({ color: 0x0b1630, roughness: 0.9 })); hole.position.y = 0.82; g.add(hole);
    }
    landmarkGroup.add(g);
  }
  {
    const jm = new THREE.Group(); jm.position.set(3.34, 0, -0.44);
    for (let i = 0; i < 6; i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(0.2 - i * 0.022, 0.13, 0.2 - i * 0.022), towerMat); b.position.y = 0.065 + i * 0.13; jm.add(b); }
    const top = new THREE.Mesh(new THREE.ConeGeometry(0.045, 0.2, 8), towerMat); top.position.y = 0.88; jm.add(top);
    landmarkGroup.add(jm);
  }
  scene.add(landmarkGroup);

  // ---------- 水域文字 ----------
  const textGroup = new THREE.Group();
  const addFlatText = (text, x, z, scale, rot = 0, color = '#8fd0ff', opacity = 0.75) => {
    const { tex, aspect } = textTexture(text, { size: 64, color, spacing: 10 });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(scale * aspect, scale), new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity, depthWrite: false }));
    m.rotation.x = -Math.PI / 2;
    m.rotation.z = rot;
    m.position.set(x, LAYER_Y.text, z);
    m.renderOrder = 2;
    textGroup.add(m);
    return m;
  };
  const nearestOnLine = (L, R, tx, tz) => {
    let best = 0, bd = Infinity;
    for (let i = 0; i < L.length; i++) {
      const cx = (L[i][0] + R[i][0]) * 0.5 * K, cz = (L[i][1] + R[i][1]) * 0.5 * K;
      const d = Math.hypot(cx - tx, cz - tz);
      if (d < bd) { bd = d; best = i; }
    }
    const i = Math.max(1, Math.min(L.length - 2, best));
    const cx = (L[i][0] + R[i][0]) * 0.5 * K, cz = (L[i][1] + R[i][1]) * 0.5 * K;
    const dx = (L[i + 1][0] - L[i - 1][0]), dz = (L[i + 1][1] - L[i - 1][1]);
    return { x: cx, z: cz, rot: -Math.atan2(dz, dx) };
  };
  {
    const a = nearestOnLine(BASEMAP.river.L, BASEMAP.river.R, 1.6, 3.4);
    addFlatText('黄浦江', a.x, a.z, 0.55, a.rot + (Math.cos(a.rot) < 0 ? Math.PI : 0));
    const b = nearestOnLine(BASEMAP.suzhou.L, BASEMAP.suzhou.R, -2.4, -1.0);
    addFlatText('苏州河', b.x, b.z - 0.22, 0.34, 0, '#8fd0ff', 0.7);
    addFlatText('长 江 口', 14, -36, 1.5, 0, '#6fa8dc', 0.5);
    addFlatText('杭 州 湾', -8, 60, 1.5, 0, '#6fa8dc', 0.5);
    addFlatText('东 海', 56, 22, 2.2, 0, '#6fa8dc', 0.45);
    if (BASEMAP.lakes[1]) { const r = BASEMAP.lakes[1].ring; const cx = r.reduce((s, p) => s + p[0], 0) / r.length * K, cz = r.reduce((s, p) => s + p[1], 0) / r.length * K; addFlatText('淀山湖', cx, cz, 0.7, 0, '#bfe4ff', 0.8); }
  }
  scene.add(textGroup);

  // ---------- 图钉 ----------
  const haloTex = haloTexture();
  const beamTex = beamTexture();
  const pinGroup = new THREE.Group();
  scene.add(pinGroup);
  const glowLight = new THREE.PointLight(0xffffff, 0, 9, 1.6);
  scene.add(glowLight);
  const pins = [];
  const hitMeshes = [];
  for (const a of attractions) {
    const t = TIERS[a.tier];
    const g = new THREE.Group();
    g.position.set(a.x, 0, a.z);
    const H = t.height;
    const c = new THREE.Color(t.color);
    const pg = new THREE.CylinderGeometry(0.04, 0.085, H, 14, 1, true);
    pg.translate(0, H / 2, 0);
    const pc = new Float32Array(pg.attributes.position.count * 4);
    for (let i = 0; i < pg.attributes.position.count; i++) {
      const k = pg.attributes.position.getY(i) / H;
      pc.set([c.r, c.g, c.b, 0.18 + 0.7 * k], i * 4);
    }
    pg.setAttribute('color', new THREE.BufferAttribute(pc, 4));
    const pillar = new THREE.Mesh(pg, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false, side: THREE.DoubleSide }));
    pillar.renderOrder = 3;
    g.add(pillar);
    let headGeo;
    if (a.tier === 1) headGeo = new THREE.IcosahedronGeometry(t.head, 1);
    else if (a.tier === 2) headGeo = new THREE.OctahedronGeometry(t.head * 1.12, 0);
    else headGeo = new THREE.SphereGeometry(t.head * 0.92, 20, 14);
    const headMat = new THREE.MeshStandardMaterial({ color: t.color, emissive: t.color, emissiveIntensity: 0.42, roughness: 0.28, metalness: 0.25, flatShading: a.tier !== 3 });
    const head = new THREE.Mesh(headGeo, headMat);
    head.position.y = H + t.head * 0.55;
    g.add(head);
    if (a.tier === 1) {
      const crown = new THREE.Mesh(new THREE.TorusGeometry(t.head * 1.55, 0.022, 8, 40), new THREE.MeshBasicMaterial({ color: t.color, transparent: true, opacity: 0.85 }));
      crown.rotation.x = Math.PI / 2 - 0.35;
      crown.position.y = head.position.y;
      g.add(crown);
      head.userData.crown = crown;
    }
    const ring = new THREE.Mesh(new THREE.RingGeometry(t.head * 1.05, t.head * 1.42, 48), new THREE.MeshBasicMaterial({ color: t.color, transparent: true, opacity: 0.75, side: THREE.DoubleSide, depthWrite: false }));
    ring.rotation.x = -Math.PI / 2; ring.position.y = LAYER_Y.ring; ring.renderOrder = 2;
    g.add(ring);
    const ripple = new THREE.Mesh(new THREE.RingGeometry(t.head * 1.3, t.head * 1.62, 48), new THREE.MeshBasicMaterial({ color: t.color, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false }));
    ripple.rotation.x = -Math.PI / 2; ripple.position.y = LAYER_Y.ring + 0.01; ripple.renderOrder = 2; ripple.visible = false;
    g.add(ripple);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: haloTex, color: t.color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0 }));
    halo.position.y = head.position.y; halo.renderOrder = 5;
    g.add(halo);
    const bg = new THREE.CylinderGeometry(t.head * 0.62, t.head * 0.62, H * 1.3, 16, 1, true);
    bg.translate(0, H * 0.65, 0);
    const beam = new THREE.Mesh(bg, new THREE.MeshBasicMaterial({ map: beamTex, color: t.color, blending: THREE.AdditiveBlending, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide }));
    beam.renderOrder = 4;
    g.add(beam);
    const hg = new THREE.CylinderGeometry(0.42, 0.42, H + 1.0, 8);
    hg.translate(0, (H + 1.0) / 2, 0);
    const hit = new THREE.Mesh(hg, new THREE.MeshBasicMaterial({ visible: false }));
    hit.userData.id = a.id;
    g.add(hit);
    hitMeshes.push(hit);
    pinGroup.add(g);

    const el = document.createElement('div');
    el.className = 'plabel t' + a.tier;
    el.dataset.id = a.id;
    el.innerHTML = '<i></i><span></span>';
    el.querySelector('span').textContent = a.name;
    labelRoot.appendChild(el);
    pins.push({ id: a.id, data: a, tier: t, group: g, head, pillar, ring, ripple, halo, beam, hit, el, glow: 0, scale: 1, w: 0, h: 0, top: new THREE.Vector3(), sx: 0, sy: 0, shown: false });
  }
  const districtLabels = BASEMAP.districts.map((d) => {
    const el = document.createElement('div');
    el.className = 'dlabel';
    el.textContent = d.name;
    labelRoot.appendChild(el);
    return { el, pos: new THREE.Vector3(d.center[0], 0.15, d.center[1]), w: 0, h: 0, sx: 0, sy: 0, shown: false };
  });

  // ---------- 状态 ----------
  const state = { activeId: null, hoverId: null, labelsOn: true };
  const raycaster = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  const tmp = new THREE.Vector3();
  let size = { w: 1, h: 1 };
  const lineMats = [];
  scene.traverse((o) => { if (o.material && o.material.isLineMaterial) lineMats.push(o.material); });

  function resize(w, h) {
    size = { w: Math.max(1, Math.floor(w)), h: Math.max(1, Math.floor(h)) };
    renderer.setPixelRatio(pixelRatio());
    renderer.setSize(size.w, size.h, false);
    camera.aspect = size.w / size.h;
    camera.updateProjectionMatrix();
    for (const m of lineMats) m.resolution.set(size.w, size.h);
    measureHud();
  }
  // HUD（标题、图例、工具、导览条等）在标签坐标系里的占位，供标签避让
  let hudRects = [];
  function measureHud() {
    const wrap = canvas.parentElement.getBoundingClientRect();
    hudRects = [];
    for (const sel of ['#brand', '#legend', '#tools', '#tourbar', '#tourcard', '#hint']) {
      const el = document.querySelector(sel);
      if (!el || el.offsetWidth < 4 || el.offsetHeight < 4) continue;
      const r = el.getBoundingClientRect();
      hudRects.push({ x: r.left - wrap.left - 5, y: r.top - wrap.top - 5, w: r.width + 10, h: r.height + 10, hud: true });
    }
    document.dispatchEvent(new CustomEvent('hud-layout'));
  }
  function measure() {
    for (const p of pins) { p.w = p.el.offsetWidth; p.h = p.el.offsetHeight; }
    for (const d of districtLabels) { d.w = d.el.offsetWidth; d.h = d.el.offsetHeight; }
  }

  function pick(clientX, clientY) {
    const r = canvas.getBoundingClientRect();
    ndc.set(((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
    raycaster.setFromCamera(ndc, camera);
    const hits = raycaster.intersectObjects(hitMeshes, false);
    if (!hits.length) return null;
    // 以指针射线与三维图钉相交为准，保证点击的位置和实际命中景点一致
    return hits[0].object.userData.id;
  }

  // 标签避让：在锚点四周试几个候选位，优先不压 HUD、不压别的标签的位置
  function placeLabel(item, v, w, h, placed, force = false) {
    const cx = (v.x * 0.5 + 0.5) * size.w, cy = (-v.y * 0.5 + 0.5) * size.h;
    const cands = [
      [cx - w / 2, cy - h - 8], [cx - w / 2, cy + 8],
      [cx + 12, cy - h / 2], [cx - w - 12, cy - h / 2],
    ];
    let best = null, bestCost = Infinity;
    for (const [x0, y0] of cands) {
      const x = Math.round(x0), y = Math.round(y0);
      const vis = v.z < 1 && v.z > -1 && x > -w && x < size.w && y > -h && y < size.h;
      if (!vis) continue;
      let cost = 0;
      for (const r of placed) {
        const ox = Math.min(x + w, r.x + r.w) - Math.max(x, r.x);
        const oy = Math.min(y + h, r.y + r.h) - Math.max(y, r.y);
        if (ox > -5 && oy > -4) cost += (ox + 5) * (oy + 4) * (r.hud ? 6 : 1);
      }
      if (cost < bestCost) { bestCost = cost; best = { x, y }; }
      if (cost === 0) break;
    }
    if (!best) { item.sx = Math.round(cx); item.sy = Math.round(cy); return false; }
    item.sx = best.x; item.sy = best.y;
    if (bestCost > 0 && !force) return false;
    placed.push({ x: best.x, y: best.y, w, h });
    return true;
  }

  let lastNear = -1, lastFar = -1;

  function update(dt, time) {
    const camDist = camera.position.distanceTo(controls.target);
    // 近远裁剪面只在距离变化明显时重算，避免每帧重算投影矩阵
    const near = THREE.MathUtils.clamp(camDist * 0.01, 0.03, 2);
    const far = camDist * 6 + 700;
    if (Math.abs(near - camera.near) > camera.near * 0.04 || Math.abs(far - camera.far) > 2) {
      camera.near = near;
      camera.far = far;
      camera.updateProjectionMatrix();
    }
    if (!controls.autoRotate) {
      // 释放旧的自动转角增量，避免极近岸进目标时出现球面距离/角度抖动
      if (controls._sphericalDelta) controls._sphericalDelta.set(0, 0, 0);
      if (controls._panOffset) controls._panOffset.set(0, 0, 0);
      if (controls._scale !== undefined) controls._scale = 1;
    }
    controls.update(dt);
    camera.updateMatrixWorld();

    let activeGlow = 0, activePin = null;
    const placed = hudRects.slice();
    const order = pins.slice().sort((a, b) => {
      const pa = (a.id === state.activeId ? -10 : a.id === state.hoverId ? -5 : 0) + a.tier.height * 0.01;
      const pb = (b.id === state.activeId ? -10 : b.id === state.hoverId ? -5 : 0) + b.tier.height * 0.01;
      return pa - pb;
    });
    for (const p of order) {
      const d = camera.position.distanceTo(p.group.position);
      const s = THREE.MathUtils.clamp(d / 42, 0.42, 4.2);
      p.scale = s;
      p.group.scale.setScalar(s);
      const target = p.id === state.activeId ? 1 : p.id === state.hoverId ? 0.45 : 0;
      p.glow += (target - p.glow) * Math.min(1, dt * 7);
      if (Math.abs(target - p.glow) < 0.002) p.glow = target;
      const pulse = 0.5 + 0.5 * Math.sin(time * 3.1);
      p.head.material.emissiveIntensity = 0.42 + p.glow * (1.55 + 0.4 * pulse);
      p.head.scale.setScalar(1 + p.glow * 0.2);
      if (p.head.userData.crown) p.head.userData.crown.scale.setScalar(1 + p.glow * 0.35);
      p.halo.material.opacity = p.glow * (0.62 + 0.2 * pulse);
      p.halo.scale.setScalar(p.tier.head * (3.6 + 0.5 * pulse));
      p.beam.material.opacity = p.glow * 0.5;
      p.ring.material.opacity = 0.6 + p.glow * 0.4;
      if (p.glow > 0.02) {
        const ph = (time * 0.5) % 1;
        p.ripple.visible = true;
        p.ripple.scale.setScalar(1 + ph * 3.4);
        p.ripple.material.opacity = (1 - ph) * 0.75 * p.glow;
      } else p.ripple.visible = false;
      if (p.glow > activeGlow) { activeGlow = p.glow; activePin = p; }
      p.top.set(p.group.position.x, (p.tier.height + p.tier.head * 1.5) * s, p.group.position.z);
    }
    if (activePin) {
      glowLight.color.set(activePin.tier.color);
      glowLight.position.copy(activePin.top);
      glowLight.intensity = activeGlow * 9;
      glowLight.distance = 7 * activePin.scale;
    } else glowLight.intensity = 0;

    // 标签布局：优先级 = 当前站 > 悬停 > 层级；当前站标签总是显示
    const visible = [];
    for (const p of order) {
      tmp.copy(p.top).project(camera);
      const show = state.labelsOn && placeLabel(p, tmp, p.w, p.h, placed, p.id === state.activeId);
      visible.push([p, show]);
    }
    for (const [p, show] of visible) {
      if (show !== p.shown || show) {
        p.el.style.transform = show ? 'translate3d(' + p.sx + 'px,' + p.sy + 'px,0)' : 'translate3d(-9999px,-9999px,0)';
      }
      if (show !== p.shown) { p.el.classList.toggle('hide', !show); p.shown = show; }
    }
    for (const dl of districtLabels) {
      tmp.copy(dl.pos).project(camera);
      // 市/区名随缩放渐显渐隐：太远太挤、太近又太占地方
      const k = THREE.MathUtils.clamp(Math.min((camDist - 14) / 16, (230 - camDist) / 55), 0, 1);
      dl.el.style.opacity = k.toFixed(2);
      const show = k > 0.35 && state.labelsOn && placeLabel(dl, tmp, dl.w, dl.h, placed);
      if (show !== dl.shown || show) dl.el.style.transform = show ? 'translate3d(' + dl.sx + 'px,' + dl.sy + 'px,0)' : 'translate3d(-9999px,-9999px,0)';
      if (show !== dl.shown) { dl.el.classList.toggle('hide', !show); dl.shown = show; }
    }
    renderer.render(scene, camera);
  }

  return {
    renderer, scene, camera, controls, pins, state,
    resize, measure, update, pick,
    setActive(id) { state.activeId = id; for (const p of pins) p.el.classList.toggle('active', p.id === id); },
    setHover(id) { state.hoverId = id; for (const p of pins) p.el.classList.toggle('hover', p.id === id); },
    setLayer(name, on) {
      if (name === 'metro') metroGroup.visible = on;
      else if (name === 'roads') roadGroup.visible = on;
      else if (name === 'buildings') { buildings.visible = on; landmarkGroup.visible = on; }
      else if (name === 'labels') state.labelsOn = on;
    },
    pinById(id) { return pins.find((p) => p.id === id); },
    // 图钉当前状态（供验收脚本读取）
    debug() {
      return pins.map((p) => ({ id: p.id, glow: +p.glow.toFixed(3), emissive: +p.head.material.emissiveIntensity.toFixed(2), halo: +p.halo.material.opacity.toFixed(2), beam: +p.beam.material.opacity.toFixed(2), ripple: p.ripple.visible, scale: +p.scale.toFixed(2), label: p.shown, x: +p.group.position.x.toFixed(2), z: +p.group.position.z.toFixed(2), sx: p.sx, sy: p.sy }));
    },
    project(id) {
      const p = pins.find((x) => x.id === id);
      tmp.copy(p.group.position).project(camera);
      return { x: (tmp.x * 0.5 + 0.5) * size.w, y: (-tmp.y * 0.5 + 0.5) * size.h, z: tmp.z };
    }
  };
}
