// 场景搭建：地形着色器、贴地边界与河流、图钉、标签
import * as THREE from 'three';
import { Line2 } from 'three/addons/lines/Line2.js';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { LineGeometry } from 'three/addons/lines/LineGeometry.js';
import { project, createHeightField } from './geo.js';

const TIER_CFG = {
  S: { h: 6.6, r: 0.74, order: 0 },
  A: { h: 4.7, r: 0.58, order: 1 },
  B: { h: 3.3, r: 0.46, order: 2 }
};
const BASE_DEPTH = 2.6; // 省域底座厚度
const HUD = ['#brand', '#tools', '#layers', '#tourbar', '#panel', '#reopen', '#credits', '#toast'];
const TIER_ORDER = { S: 0, A: 1, B: 2 };

function radialTexture(size, stops) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  const grd = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  for (const [o, col] of stops) grd.addColorStop(o, col);
  g.fillStyle = grd;
  g.fillRect(0, 0, size, size);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.NoColorSpace;
  return t;
}

function gradientTexture(w, h, draw) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

const TERRAIN_VERT = /* glsl */ `
varying vec2 vUv;
varying vec3 vWorld;
varying float vDepth;
void main() {
  vUv = uv;
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorld = wp.xyz;
  vec4 mv = viewMatrix * wp;
  vDepth = -mv.z;
  gl_Position = projectionMatrix * mv;
}`;

// 颜色贴图只有纯色：明暗全部在这里算——法线贴图给出逐像素光照，B 通道是大尺度柔和阴影，
// 蒙版 G 通道是水面：压平法线、加波光与菲涅尔，并把岸线过渡带提亮成一条浅色描边
const TERRAIN_FRAG = /* glsl */ `
uniform sampler2D uColor;
uniform sampler2D uNormal;
uniform sampler2D uMask;
uniform vec3 uLightDir;
uniform vec3 uCamPos;
uniform vec3 uFogColor;
uniform vec3 uWaterDeep;
uniform vec3 uWaterShallow;
uniform float uTime;
uniform float uFogDensity;
varying vec2 vUv;
varying vec3 vWorld;
varying float vDepth;
void main() {
  if (texture2D(uMask, vUv).r < 0.5) discard;
  vec3 col = texture2D(uColor, vUv).rgb;
  vec4 nrm = texture2D(uNormal, vUv);
  vec2 nxz = nrm.rg * 2.0 - 1.0;
  vec3 n = vec3(nxz.x, sqrt(max(0.0, 1.0 - dot(nxz, nxz))), nxz.y);
  float diff = max(dot(n, uLightDir), 0.0);
  vec3 ambient = mix(vec3(0.30, 0.36, 0.42), vec3(0.56, 0.62, 0.68), n.y * 0.5 + 0.5);
  vec3 lit = col * (ambient + vec3(1.0, 0.96, 0.88) * diff * 0.78) * (0.70 + 0.40 * nrm.b);
  float water = texture2D(uMask, vUv).g;
  if (water > 0.004) {
    vec2 p = vWorld.xz;
    float w1 = sin(p.x * 1.7 + p.y * 0.9 + uTime * 1.1);
    float w2 = sin(p.x * -0.8 + p.y * 2.1 - uTime * 0.9);
    float w3 = sin((p.x + p.y) * 3.1 + uTime * 1.7);
    vec3 wn = normalize(vec3(n.x * 0.25 + w1 * 0.035 + w3 * 0.02, 1.0, n.z * 0.25 + w2 * 0.035 + w3 * 0.02));
    vec3 v = normalize(uCamPos - vWorld);
    float fres = pow(1.0 - max(dot(v, wn), 0.0), 2.2);
    float spec = pow(max(dot(wn, normalize(uLightDir + v)), 0.0), 90.0);
    vec3 wcol = mix(uWaterDeep, uWaterShallow, 0.25 + 0.22 * (w1 * w2 * 0.5 + 0.5) + 0.45 * fres);
    wcol += vec3(0.9, 0.95, 1.0) * spec * 0.35;
    wcol += vec3(0.25, 0.55, 0.62) * water * (1.0 - water) * 4.0 * 0.35;
    lit = mix(lit, wcol, smoothstep(0.05, 0.6, water));
  }
  float fogF = 1.0 - exp(-uFogDensity * uFogDensity * vDepth * vDepth);
  gl_FragColor = vec4(mix(lit, uFogColor, fogF), 1.0);
  #include <colorspace_fragment>
}`;

const BEAM_VERT = 'varying float vY; void main(){ vY = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
const BEAM_FRAG = 'uniform vec3 uColor; uniform float uAlpha; varying float vY; void main(){ gl_FragColor = vec4(uColor, pow(1.0 - vY, 1.7) * uAlpha); }';

export function buildWorld(scene, data, assets, labelRoot, opts = {}) {
  const height = createHeightField(data.grid, data.relief);
  const bbox = data.bbox;
  const root = new THREE.Group();
  scene.add(root);
  const low = opts.quality === 'low';
  let W = 1, H = 1;
  const lineMats = [];
  const setRes = (m) => { m.resolution.set(W, H); lineMats.push(m); };

  // ------------------------------------------------------------ 地形
  const { nx, ny, step, lng0, lat0 } = data.grid;
  const pos = new Float32Array(nx * ny * 3);
  const uv = new Float32Array(nx * ny * 2);
  for (let j = 0; j < ny; j++) {
    const lat = lat0 + j * step;
    for (let i = 0; i < nx; i++) {
      const lng = lng0 + i * step;
      const p = project(lng, lat);
      const k = j * nx + i;
      pos[k * 3] = p.x;
      pos[k * 3 + 1] = height.atGrid(i, j);
      pos[k * 3 + 2] = p.z;
      uv[k * 2] = (lng - bbox.lng0) / (bbox.lng1 - bbox.lng0);
      uv[k * 2 + 1] = (lat - bbox.lat0) / (bbox.lat1 - bbox.lat0);
    }
  }
  const idx = new Uint32Array((nx - 1) * (ny - 1) * 6);
  let t = 0;
  for (let j = 0; j < ny - 1; j++) {
    for (let i = 0; i < nx - 1; i++) {
      const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1;
      idx[t++] = a; idx[t++] = b; idx[t++] = c;
      idx[t++] = b; idx[t++] = d; idx[t++] = c;
    }
  }
  const terrainGeo = new THREE.BufferGeometry();
  terrainGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  terrainGeo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  terrainGeo.setIndex(new THREE.BufferAttribute(idx, 1));

  const terrainMat = new THREE.ShaderMaterial({
    uniforms: {
      uColor: { value: assets.terrainTex },
      uNormal: { value: assets.normalTex },
      uMask: { value: assets.maskTex },
      uLightDir: { value: new THREE.Vector3(-0.48, 0.73, -0.48).normalize() }, // 西北方向来光，与烘焙阴影一致
      uCamPos: { value: new THREE.Vector3() },
      uFogColor: { value: new THREE.Color(0x0a1a2a) },
      uFogDensity: { value: 0.0021 },
      uWaterDeep: { value: new THREE.Color(0x17506f) },
      uWaterShallow: { value: new THREE.Color(0x46aada) },
      uTime: { value: 0 }
    },
    vertexShader: TERRAIN_VERT,
    fragmentShader: TERRAIN_FRAG
  });
  const terrain = new THREE.Mesh(terrainGeo, terrainMat);
  terrain.frustumCulled = false;
  root.add(terrain);

  // ------------------------------------------------------------ 省域侧壁
  {
    const P = [], C = [], I = [];
    let base = 0;
    for (const ring of data.province) {
      const n = ring.length;
      if (n < 2) continue;
      // 长边细分成不超过一格的小段，让壁顶贴合地形，不漏缝
      const vs = [];
      for (let i = 0; i + 1 < n; i++) {
        const a = project(ring[i][0], ring[i][1]), b = project(ring[i + 1][0], ring[i + 1][1]);
        const m = Math.max(1, Math.ceil(Math.hypot(b.x - a.x, b.z - a.z) / (step * 18)));
        for (let k = 0; k < m; k++) {
          const q = k / m;
          vs.push([a.x + (b.x - a.x) * q, a.z + (b.z - a.z) * q, ring[i][0] + (ring[i + 1][0] - ring[i][0]) * q, ring[i][1] + (ring[i + 1][1] - ring[i][1]) * q]);
        }
      }
      const vn = vs.length;
      if (vn < 2) continue;
      for (const [x, z, lng, lat] of vs) {
        P.push(x, height.sample(lng, lat) + 0.02, z, x, -BASE_DEPTH, z);
        C.push(0.17, 0.46, 0.50, 0.02, 0.05, 0.09);
      }
      for (let i = 0; i < vn - 1; i++) {
        const a = base + i * 2;
        I.push(a, a + 1, a + 2, a + 2, a + 1, a + 3);
      }
      base += vn * 2;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3));
    g.setIndex(I);
    g.computeVertexNormals();
    root.add(new THREE.Mesh(g, new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide })));
  }

  // ------------------------------------------------------------ 底部光晕
  {
    const floor = new THREE.Mesh(
      new THREE.PlaneGeometry(360, 360),
      new THREE.MeshBasicMaterial({ map: radialTexture(256, [[0, 'rgba(46,120,150,0.42)'], [0.35, 'rgba(26,70,104,0.24)'], [0.7, 'rgba(12,34,58,0.08)'], [1, 'rgba(0,0,0,0)']]), transparent: true, depthWrite: false, fog: false })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -BASE_DEPTH - 0.05;
    floor.renderOrder = -5;
    root.add(floor);
  }

  // ------------------------------------------------------------ 贴地线条：边界、河流
  // 把折线转成场景坐标，长边细分后逐点贴地；返回一条屏幕像素宽度的粗线
  function drape(lines, { color, width, opacity, lift = 0.12, maxSeg = 0.35, order = 2 }) {
    const pts = [];
    for (const line of lines) {
      let px = 0, pz = 0;
      for (let i = 0; i < line.length; i++) {
        const p = project(line[i][0], line[i][1]);
        if (i > 0) {
          const m = Math.max(1, Math.ceil(Math.hypot(p.x - px, p.z - pz) / maxSeg));
          for (let k = 0; k < m; k++) {
            const t0 = k / m, t1 = (k + 1) / m;
            const ax = px + (p.x - px) * t0, az = pz + (p.z - pz) * t0;
            const bx = px + (p.x - px) * t1, bz = pz + (p.z - pz) * t1;
            pts.push(ax, height.sampleXZ(ax, az) + lift, az, bx, height.sampleXZ(bx, bz) + lift, bz);
          }
        }
        px = p.x; pz = p.z;
      }
    }
    if (!pts.length) return null;
    const geo = new LineSegmentsGeometry();
    geo.setPositions(pts);
    const mat = new LineMaterial({ color, linewidth: width, transparent: true, opacity, depthWrite: false });
    setRes(mat);
    const line = new LineSegments2(geo, mat);
    line.frustumCulled = false;
    line.renderOrder = order;
    root.add(line);
    return line;
  }

  const layers = { borders: true, places: true, cities: true };
  const borderLines = [];
  for (const p of data.prefectures) {
    const l = drape(p.rings, { color: 0xd6f1fa, width: 1.0, opacity: 0.30, lift: 0.11 });
    if (l) borderLines.push(l);
  }
  const provinceLine = drape(data.province, { color: 0xffffff, width: 2.2, opacity: 0.86, lift: 0.16, order: 3 });
  const riverLines = [];
  for (const [tier, width, opacity] of [[1, 2.6, 0.95], [2, 1.7, 0.78], [3, 1.15, 0.52]]) {
    const l = drape(data.rivers.filter((r) => r.tier === tier).flatMap((r) => r.lines), { color: 0x5cc8f2, width, opacity, lift: 0.1 });
    if (l) riverLines.push(l);
  }

  // ------------------------------------------------------------ 图钉
  const glowTex = radialTexture(128, [[0, 'rgba(255,255,255,1)'], [0.22, 'rgba(255,255,255,0.55)'], [0.55, 'rgba(255,255,255,0.13)'], [1, 'rgba(255,255,255,0)']]);
  const coreTex = radialTexture(128, [[0, 'rgba(255,255,255,1)'], [0.2, 'rgba(255,255,255,0.92)'], [0.5, 'rgba(255,255,255,0.22)'], [1, 'rgba(255,255,255,0)']]);
  const stemGeos = {}, headGeos = {}, beamGeos = {}, torusGeos = {};
  for (const [k, c] of Object.entries(TIER_CFG)) {
    stemGeos[k] = new THREE.CylinderGeometry(c.r * 0.16, c.r * 0.36, c.h, 20, 1, false);
    stemGeos[k].translate(0, c.h / 2, 0);
    headGeos[k] = new THREE.SphereGeometry(c.r, low ? 24 : 36, low ? 16 : 24);
    beamGeos[k] = new THREE.CylinderGeometry(0.03, c.r * 0.26, c.h * 1.7, 16, 1, true);
    beamGeos[k].translate(0, c.h * 0.85, 0);
    torusGeos[k] = new THREE.TorusGeometry(c.r * 1.6, 0.045, 10, 64);
    torusGeos[k].rotateX(Math.PI / 2);
  }

  // 引线层：标签被挪开时用线指向图钉（位于标签层之下、画布之上）
  const app = labelRoot.parentNode;
  const leaderSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  leaderSvg.setAttribute('class', 'leaders');
  leaderSvg.setAttribute('aria-hidden', 'true');
  app.insertBefore(leaderSvg, labelRoot);
  const placeRoot = document.createElement('div');
  placeRoot.className = 'places';
  labelRoot.appendChild(placeRoot);

  const pins = [];
  const hitMeshes = [];
  for (const a of data.attractions) {
    const cfg = TIER_CFG[a.tier];
    const color = new THREE.Color(data.tiers[a.tier].color);
    const p = project(a.lng, a.lat);
    const y0 = height.sample(a.lng, a.lat);
    const g = new THREE.Group();
    g.position.set(p.x, y0, p.z);

    const stem = new THREE.Mesh(stemGeos[a.tier], new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.3, roughness: 0.4, metalness: 0.15 }));
    const head = new THREE.Mesh(headGeos[a.tier], new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.42, roughness: 0.25, metalness: 0.1 }));
    head.position.y = cfg.h;
    g.add(stem, head);

    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.3 }));
    halo.position.y = cfg.h;
    halo.renderOrder = 5;
    const core = new THREE.Sprite(new THREE.SpriteMaterial({ map: coreTex, color: color.clone().lerp(new THREE.Color(0xffffff), 0.6), blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false, transparent: true, opacity: 0 }));
    core.position.y = cfg.h;
    core.renderOrder = 6;
    const beam = new THREE.Mesh(beamGeos[a.tier], new THREE.ShaderMaterial({
      uniforms: { uColor: { value: color.clone() }, uAlpha: { value: 0 } },
      vertexShader: BEAM_VERT, fragmentShader: BEAM_FRAG,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide
    }));
    beam.renderOrder = 5;
    beam.visible = false;
    g.add(halo, core, beam);
    let torus = null;
    if (a.tier === 'S') {
      torus = new THREE.Mesh(torusGeos.S, new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.32, depthWrite: false }));
      torus.position.y = cfg.h;
      torus.renderOrder = 5;
      g.add(torus);
    }
    const hit = new THREE.Mesh(
      new THREE.CylinderGeometry(cfg.r, cfg.r, cfg.h + cfg.r * 3.6, 16),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    // 无碰撞容差时按屏幕线段挑食；只有射线确实命中可见针柱才由此消歧。
    hit.position.y = (cfg.h + cfg.r * 2.6) / 2;
    hit.userData.id = a.id;
    g.add(hit);
    hitMeshes.push(hit);
    root.add(g);

    const label = document.createElement('button');
    label.type = 'button';
    label.className = 'plabel tier-' + a.tier;
    label.dataset.id = a.id;
    label.innerHTML = '<i class="pl-dot"></i><span class="pl-name"></span><b class="pl-tier"></b>';
    label.querySelector('.pl-name').textContent = a.name;
    label.querySelector('.pl-tier').textContent = a.tier;
    label.style.opacity = '0';
    label.style.pointerEvents = 'none';
    label.addEventListener('click', (e) => { e.stopPropagation(); opts.onPick?.(a.id); });
    label.addEventListener('pointerenter', () => opts.onHover?.(a.id));
    label.addEventListener('pointerleave', () => opts.onHover?.(null));
    labelRoot.appendChild(label);
    const NS = 'http://www.w3.org/2000/svg';
    const leader = document.createElementNS(NS, 'path');
    leader.setAttribute('class', 'leader tier-' + a.tier);
    leader.style.opacity = '0';
    leaderSvg.appendChild(leader);
    const leaderDot = document.createElementNS(NS, 'circle');
    leaderDot.setAttribute('class', 'leader-dot tier-' + a.tier);
    leaderDot.setAttribute('r', '2.6');
    leaderDot.style.opacity = '0';
    leaderSvg.appendChild(leaderDot);

    pins.push({
      id: a.id, name: a.name, tier: a.tier, order: TIER_ORDER[a.tier], cfg, color, group: g, stem, head, halo, core, beam, torus, hit, label, leader, leaderDot,
      x: p.x, z: p.z, y0,
      headWorld: new THREE.Vector3(p.x, y0 + cfg.h, p.z),
      labelWorld: new THREE.Vector3(p.x, y0 + cfg.h + cfg.r + 0.3, p.z),
      baseWorld: new THREE.Vector3(p.x, y0, p.z),
      sh: { x: 0, y: 0, ok: false }, sb: { x: 0, y: 0, ok: false }, sl: { x: 0, y: 0, ok: false },
      lw: 0, lh: 0, _lx: 0, _ly: 0, _placed: false, _want: false, labelShown: false,
      act: 0, actTarget: 0, hover: 0, hovered: false, headPx: 10
    });
  }
  const pinById = (id) => pins.find((p) => p.id === id) || null;

  // 所有图钉的底环：合并成一条贴地线，颜色按层级写入顶点色
  {
    const pts = [], cols = [];
    const SEG = low ? 28 : 48;
    for (const p of pins) {
      const r = p.cfg.r * 1.75;
      for (let i = 0; i < SEG; i++) {
        const a0 = (i / SEG) * Math.PI * 2, a1 = ((i + 1) / SEG) * Math.PI * 2;
        const x0 = p.x + Math.cos(a0) * r, z0 = p.z + Math.sin(a0) * r;
        const x1 = p.x + Math.cos(a1) * r, z1 = p.z + Math.sin(a1) * r;
        pts.push(x0, height.sampleXZ(x0, z0) + 0.09, z0, x1, height.sampleXZ(x1, z1) + 0.09, z1);
        for (let k = 0; k < 2; k++) cols.push(p.color.r, p.color.g, p.color.b);
      }
    }
    const geo = new LineSegmentsGeometry();
    geo.setPositions(pts);
    geo.setColors(cols);
    const mat = new LineMaterial({ linewidth: 1.5, transparent: true, opacity: 0.55, depthWrite: false, vertexColors: true });
    setRes(mat);
    const line = new LineSegments2(geo, mat);
    line.frustumCulled = false;
    line.renderOrder = 4;
    root.add(line);
  }

  // 当前站的脉冲环（共用 3 个，按相位错开）
  function makeRing(segs, width) {
    const geo = new LineGeometry();
    geo.setPositions(new Float32Array((segs + 1) * 3));
    const mat = new LineMaterial({ color: 0xffffff, linewidth: width, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    setRes(mat);
    const line = new Line2(geo, mat);
    line.frustumCulled = false;
    line.renderOrder = 4;
    line.visible = false;
    root.add(line);
    return { line, geo, mat, segs, arr: geo.attributes.instanceStart.data.array };
  }
  const pulseRings = [0, 1, 2].map(() => makeRing(low ? 40 : 72, 2.4));
  function updateRing(ring, cx, cz, radius, opacity) {
    const { arr, segs } = ring;
    for (let i = 0; i < segs; i++) {
      const a0 = (i / segs) * Math.PI * 2, a1 = ((i + 1) / segs) * Math.PI * 2;
      const x0 = cx + Math.cos(a0) * radius, z0 = cz + Math.sin(a0) * radius;
      const x1 = cx + Math.cos(a1) * radius, z1 = cz + Math.sin(a1) * radius;
      const o = i * 6;
      arr[o] = x0; arr[o + 1] = height.sampleXZ(x0, z0) + 0.1; arr[o + 2] = z0;
      arr[o + 3] = x1; arr[o + 4] = height.sampleXZ(x1, z1) + 0.1; arr[o + 5] = z1;
    }
    ring.geo.attributes.instanceStart.data.needsUpdate = true;
    ring.mat.opacity = opacity;
  }

  // ------------------------------------------------------------ 地名：城市、山峰、湖泊、河流
  const places = [];
  function addPlace(text, lng, lat, cls, extra = {}) {
    const el = document.createElement('div');
    el.className = 'place ' + cls;
    el.style.opacity = '0'; // 首次布局前先藏起来，否则尚未定位的标签会堆在坐标原点
    el.textContent = text;
    if (extra.sub) {
      const em = document.createElement('em');
      em.textContent = extra.sub;
      el.appendChild(em);
    }
    placeRoot.appendChild(el);
    const p = project(lng, lat);
    places.push({ el, world: new THREE.Vector3(p.x, height.sample(lng, lat) + 0.5, p.z), s: { x: 0, y: 0, ok: false }, shown: false, lw: 0, lh: 0, cls, ...extra });
  }
  for (const c of data.cities) addPlace(c.name, c.lng, c.lat, c.level === 1 ? 'city' : 'county');
  for (const p of data.peaks) addPlace(p.name, p.lng, p.lat, 'peak', { sub: p.ele + 'm' });
  data.lakes.forEach((l, i) => addPlace(l.name, l.lng, l.lat, 'lake', { rank: i }));
  for (const p of data.osmPlaces || []) addPlace(p.name, p.lng, p.lat, p.cls === 'park' ? 'lake' : 'county', { rank: 10 + p.rank, tier: p.tier, osmPlace: true });
  for (const l of data.riverLabels || []) {
    const a = project(l.a[0], l.a[1]), b = project(l.b[0], l.b[1]);
    addPlace(l.text, l.lng, l.lat, 'river', { tier: l.tier, ax: a.x, az: a.z, bx: b.x, bz: b.z });
  }

  // 避让优先级：地级市 > 山峰 > 湖泊 > 河流（长的优先）> 县城
  const order = { city: 0, peak: 1, lake: 2, river: 3, county: 4 };
  places.sort((a, b) => (order[a.cls] - order[b.cls]) || ((a.tier || 0) - (b.tier || 0)) || ((a.rank || 0) - (b.rank || 0)));

  // ------------------------------------------------------------ 状态与更新
  let activeId = null;
  let hoverId = null;
  let animOn = true;

  function setActive(id) {
    activeId = id;
    for (const p of pins) {
      const on = p.id === id;
      p.actTarget = on ? 1 : 0;
      p.label.classList.toggle('is-active', on);
      p.lw = 0; // 激活后字重变化，重新量取标签尺寸
      p.label.style.zIndex = on ? '60' : String(30 - p.order * 10);
    }
  }
  function setHover(id) { hoverId = id; for (const p of pins) p.hovered = p.id === id; }
  function setAnim(on) { animOn = on; }
  function setLayer(name, on) {
    layers[name] = on;
    if (name === 'borders') for (const l of borderLines) l.visible = on;
    for (const p of places) p.lw = 0;
  }

  const _pv = new THREE.Vector3();
  function proj(v, out) {
    const q = _pv.copy(v).project(camera);
    out.x = (q.x * 0.5 + 0.5) * W;
    out.y = (-q.y * 0.5 + 0.5) * H;
    out.ok = q.z > -1 && q.z < 1 && Math.abs(q.x) < 1.25 && Math.abs(q.y) < 1.25;
    return out;
  }
  let camera = null;
  const hit = (r, o, gap) => r.x < o.x + o.w + gap && r.x + r.w + gap > o.x && r.y < o.y + o.h + gap && r.y + r.h + gap > o.y;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  // HUD（标题图例、工具条、图层开关、导览条、侧栏、展开按钮）当作障碍，避免标签被它们盖住
  function hudRects() {
    const out = [];
    const sr = app.getBoundingClientRect();
    for (const sel of HUD) {
      const el = document.querySelector(sel);
      if (!el) continue;
      // 收起/隐藏的界面（侧栏、展开按钮、提示气泡）不该继续占位
      if (el.closest('.closed') || el.hidden || el.offsetParent === null) continue;
      if ((sel === '#reopen' || sel === '#toast') && !el.classList.contains('show')) continue;
      const r = el.getBoundingClientRect();
      const x = r.left - sr.left, y = r.top - sr.top;
      if (r.width < 4 || r.height < 4 || x > W || y > H || x + r.width < 0 || y + r.height < 0) continue;
      out.push({ x: x - 6, y: y - 6, w: r.width + 12, h: r.height + 12, hud: true });
    }
    return out;
  }

  // 标签布局：自动避让堆叠，被挪开的标签用引线指向图钉；找不到位置时退回重叠，绝不隐藏
  function layoutPinLabels(placed) {
    const M = 8, GAP = 5;
    const shown = [];
    for (const p of pins) {
      p._placed = false;
      if (!p._want) continue;
      if (!p.lw) { p.lw = p.label.offsetWidth || 90; p.lh = p.label.offsetHeight || 24; }
      shown.push(p);
    }
    // 优先级：当前站 > 悬停 > 等级 > 屏幕更靠下（离视点更近）
    shown.sort((a, b) => (b.actTarget - a.actTarget) || (b.hovered - a.hovered) || (a.order - b.order) || (b.sl.y - a.sl.y) || (a.sl.x - b.sl.x));
    const heads = [];
    for (const p of pins) if (p.sh.ok) heads.push({ p, x: p.sh.x - 13, y: p.sh.y - 13, w: 26, h: 26 });
    const area = (r, o, gap) => Math.max(0, Math.min(r.x + r.w, o.x + o.w + gap) - Math.max(r.x, o.x - gap)) * Math.max(0, Math.min(r.y + r.h, o.y + o.h + gap) - Math.max(r.y, o.y - gap));
    for (const p of shown) {
      const w = p.lw, h = p.lh;
      const ax = p.sl.x, ay = p.sl.y - 5; // 自然位置：标签底边中点位于图钉正上方
      const dx1 = w / 2 + 26, step = h + 3;
      // 候选：正上方 → 左右两侧 → 逐层上下铺开（密集区最多铺 6 层）
      const cands = [[0, 0], [-dx1, -h * 0.2], [dx1, -h * 0.2], [-dx1 - 8, 0], [dx1 + 8, 0]];
      for (let k = 1; k <= 6; k++) {
        cands.push([0, -step * k], [-dx1, -step * k], [dx1, -step * k]);
        if (k >= 2) cands.push([-dx1, step * (k - 1)], [dx1, step * (k - 1)], [0, step * (k - 1)]);
      }
      let best = null, bestCost = Infinity, bestHead = null;
      for (const [dx, dy] of cands) {
        const r = { x: ax + dx - w / 2, y: ay + dy - h, w, h };
        if (r.x < M || r.x + r.w > W - M || r.y < M || r.y + r.h > H - M) continue;
        if (heads.some(hd=>hd.p===p&&hit(r,hd,2))) continue;
        let cost = 0;
        // 标签重叠与遮挡图针必须一起计入代价；后者不能在标签碰撞的备选分支中丢失。
        // 尤其城区针距很近，引线允许挪标签，但另一站的针尖仍应留给 Canvas 真实拾取。
        for (const o of placed) if (hit(r, o, GAP)) cost += area(r, o, GAP) * (o.hud ? 4 : 1);
        for (const hd of heads) if (hit(r, hd, 2)) cost += 800 + area(r, hd, 2) * 12;
        if (cost < 1e-6) { best = r; break; }
        if (cost < bestCost) { bestCost = cost; best = r; }
      }
      if (!best) best = bestHead || { x: clamp(ax - w / 2, M, W - M - w), y: clamp(ay - h, M, H - M - h), w, h };
      p._placed = true;
      const x0 = ax - w / 2, y0 = ay - h;
      p._lx = best.x; p._ly = best.y;
      placed.push(best);
      if (Math.abs(best.x - x0) > 6 || Math.abs(best.y - y0) > 6) {
        const left = best.x, right = best.x + w, top = best.y, bot = best.y + h;
        const ex = p.sl.x, ey = p.sl.y, cx = left + w / 2;
        let sx, sy;
        if (ey >= bot) { sx = ex >= cx + 6 ? right : ex <= cx - 6 ? left : cx; sy = bot; }
        else if (ey <= top) { sx = ex >= cx + 6 ? right : ex <= cx - 6 ? left : cx; sy = top; }
        else { sx = ex < left ? left : right; sy = clamp(ey, top + 5, bot - 5); }
        p.leader.setAttribute('d', 'M' + sx.toFixed(1) + ' ' + sy.toFixed(1) + 'L' + ex.toFixed(1) + ' ' + ey.toFixed(1));
        p.leaderDot.setAttribute('cx', ex.toFixed(1));
        p.leaderDot.setAttribute('cy', ey.toFixed(1));
        p.leader.style.opacity = (0.45 + p.act * 0.45).toFixed(2);
        p.leaderDot.style.opacity = (0.7 + p.act * 0.3).toFixed(2);
      } else {
        p.leader.style.opacity = '0';
        p.leaderDot.style.opacity = '0';
      }
    }
    for (const p of pins) {
      const vis = p._want && p._placed;
      if (vis !== p.labelShown) {
        p.labelShown = vis;
        p.label.style.opacity = vis ? '1' : '0';
        p.label.style.pointerEvents = vis ? 'auto' : 'none';
      }
      if (vis) p.label.style.transform = 'translate3d(' + p._lx.toFixed(2) + 'px,' + p._ly.toFixed(2) + 'px,0)';
      if (!vis) { p.leader.style.opacity = '0'; p.leaderDot.style.opacity = '0'; }
    }
  }

  function layoutPlaces(placed, camDist) {
    // 按缩放距离决定哪些地名出现：总览只有地级市与干流，拉近后依次出现名山、湖泊、县城、支流
    const near = camDist;
    const want = (q) => {
      switch (q.cls) {
        case 'city': return layers.cities && near > 26;
        case 'county': return q.osmPlace ? layers.places && near < (q.tier > 1 ? 55 : 100) : layers.cities && near < 100;
        case 'peak': return layers.places && near < 125;
        case 'lake': return layers.places && (q.rank < 12 ? near < 125 : near < 85);
        default: return layers.places && (q.tier === 1 ? near < 150 : q.tier === 2 ? near < 100 : near < 70);
      }
    };
    for (const q of places) {
      proj(q.world, q.s);
      if (q.cls === 'river') {
        // 河名沿河道方向排布：角度取两端点的屏幕方向，并归一到从左往右读
        const ax = q.s.x, ay = q.s.y;
        proj({ x: q.bx, y: q.world.y, z: q.bz }, _pb);
        const ang = Math.atan2(_pb.y - ay, _pb.x - ax);
        q.angle = ang > Math.PI / 2 ? ang - Math.PI : ang < -Math.PI / 2 ? ang + Math.PI : ang;
      }
      q._want = q.s.ok && want(q) && q.s.x > -20 && q.s.x < W + 20 && q.s.y > -10 && q.s.y < H + 10;
    }
    for (const q of places) {
      let show = q._want;
      if (show) {
        if (!q.lw) { q.lw = q.el.offsetWidth || 40; q.lh = q.el.offsetHeight || 16; }
        const w = q.lw, h = q.lh, c = Math.abs(Math.cos(q.angle || 0)), s = Math.abs(Math.sin(q.angle || 0));
        const r = { x: q.s.x - (w * c + h * s) / 2, y: q.s.y - (w * s + h * c) / 2, w: w * c + h * s, h: w * s + h * c };
        if (r.x < 4 || r.x + r.w > W - 4 || r.y < 4 || r.y + r.h > H - 4) show = false;
        if (show && placed.some((o) => hit(r, o, 3))) show = false;
        if (show) placed.push(r);
      }
      if (show !== q.shown) {
        q.shown = show;
        q.el.style.opacity = show ? '1' : '0';
      }
      if (show) {
        const rot = q.angle ? ' rotate(' + (q.angle * 180 / Math.PI).toFixed(1) + 'deg)' : '';
        q.el.style.transform = 'translate3d(' + q.s.x.toFixed(1) + 'px,' + q.s.y.toFixed(1) + 'px,0) translate(-50%,-50%)' + rot;
      }
    }
  }
  const _pb = { x: 0, y: 0, ok: false };
  const _pt = new THREE.Vector3();

  function update(dt, time, cam, camDist) {
    camera = cam;
    const tanHalf = Math.tan((cam.fov * Math.PI) / 360);
    for (const p of pins) {
      const k = animOn ? 1 - Math.exp(-dt * 8) : 1;
      p.act += (p.actTarget - p.act) * k;
      if (Math.abs(p.actTarget - p.act) < 0.003) p.act = p.actTarget;
      p.hover += ((p.hovered ? 1 : 0) - p.hover) * (animOn ? 1 - Math.exp(-dt * 14) : 1);
      if (p.hover < 0.003) p.hover = 0;
      if (p.hover < 0.003) p.hover = 0;
      const a = p.act, hv = p.hover;
      const pulse = animOn ? Math.sin(time * 3.0) : 0;
      p.head.material.emissiveIntensity = 0.42 + a * 1.5 + hv * 0.35 + a * pulse * 0.18;
      p.head.scale.setScalar(1 + a * 0.18 + hv * 0.1);
      p.stem.material.emissiveIntensity = 0.3 + a * 0.85 + hv * 0.2;
      // 光晕/光核按屏幕尺寸设下限：拉远时不缩成看不见的点
      const dist = cam.position.distanceTo(p.headWorld);
      const wpp = (2 * dist * tanHalf) / Math.max(1, H);
      const hs = Math.max(p.cfg.r * (3.6 + a * 2.2 + a * pulse * 0.3), 10 * wpp);
      p.halo.scale.set(hs, hs, 1);
      p.halo.material.opacity = 0.30 + a * 0.42 + hv * 0.14;
      const cs = Math.max(p.cfg.r * (1.9 + a * 1.1), 6 * wpp);
      p.core.scale.set(cs, cs, 1);
      p.core.material.opacity = a * 0.55;
      p.beam.material.uniforms.uAlpha.value = a * 0.55;
      p.beam.visible = a > 0.01;
      p.core.visible = a > 0.01;
      if (p.torus) {
        p.torus.rotation.z += (animOn ? dt : 0) * (0.35 + a * 1.5);
        p.torus.material.opacity = 0.32 + a * 0.68;
        p.torus.scale.setScalar(1 + a * 0.25);
      }
      proj(p.headWorld, p.sh);
      proj(p.baseWorld, p.sb);
      proj(p.labelWorld, p.sl);
      p.headPx = p.cfg.r / wpp;
    }

    const ap = activeId ? pinById(activeId) : null;
    for (let i = 0; i < pulseRings.length; i++) {
      const r = pulseRings[i];
      r.line.visible = !!ap && ap.act > 0.01;
      if (!r.line.visible) continue;
      const ph = animOn ? (time * 0.5 + i / pulseRings.length) % 1 : i / pulseRings.length;
      r.mat.color.copy(ap.color);
      updateRing(r, ap.x, ap.z, 0.5 + ph * (2.4 + ap.cfg.r * 2.2), ap.act * Math.pow(1 - ph, 1.4) * 0.85);
    }

    terrainMat.uniforms.uTime.value = time;
    terrainMat.uniforms.uCamPos.value.copy(cam.position);

    // 标签：远景只显示 S 级，拉近后依次显示 A、B 级；当前站始终显示
    const minTier = camDist > 118 ? 0 : camDist > 70 ? 1 : 2;
    // 图钉在画面外时不显示标签（否则全挤到边缘），当前站除外
    for (const p of pins) {
      const inView = p.sl.x >= 0 && p.sl.x <= W && p.sl.y >= 0 && p.sl.y <= H;
      p._want = p.sl.ok && (inView || p.actTarget > 0.5) && (p.actTarget > 0.5 || p.hovered || p.order <= minTier);
    }
    const placed = hudRects();
    layoutPinLabels(placed);
    layoutPlaces(placed, camDist);
  }

  function resize(w, h) {
    W = Math.max(1, w);
    H = Math.max(1, h);
    for (const m of lineMats) m.resolution.set(W, H);
  }
  function measure() { for (const p of pins) p.lw = 0; for (const q of places) q.lw = 0; }

  // 省界上的采样点与各图钉顶部，供相机自动取景
  function boundsPoints() {
    const out = [];
    for (const ring of data.province) {
      const stride = Math.max(1, Math.floor(ring.length / 60));
      for (let i = 0; i < ring.length; i += stride) {
        const p = project(ring[i][0], ring[i][1]);
        out.push(new THREE.Vector3(p.x, height.sample(ring[i][0], ring[i][1]), p.z));
      }
    }
    for (const p of pins) out.push(p.headWorld, p.labelWorld);
    return out;
  }

  return {
    root, height, pins, hitMeshes, places, layers,
    setActive, setHover, setAnim, setLayer, pinById, update, resize, measure, boundsPoints,
    fxState() { return { ring: true, pulse: pulseRings[0].line.visible, beam: !!(activeId && pinById(activeId) && pinById(activeId).beam.visible) }; },
    get activeId() { return activeId; },
    get hoverId() { return hoverId; }
  };
}
