// 广东 3D 场景：真实地形（独立 Terrarium DEM）、海面、贴地湖泊 / 公园、河流、市界、20 枚针柱、真实 OSM 标签、相机控制
import * as THREE from 'three';
import { Line2 } from 'three/addons/lines/Line2.js';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { LineGeometry } from 'three/addons/lines/LineGeometry.js';
import { CFG, WORLD, TIERS, ll2xz, clamp } from './config.js';
import { MapControls } from './controls.js';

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
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  return new THREE.CanvasTexture(c);
}

function probeGPU() {
  try {
    const c = document.createElement('canvas');
    const gl = c.getContext('webgl2') || c.getContext('webgl');
    if (!gl) return { name: '' };
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    const name = dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : '';
    const lose = gl.getExtension('WEBGL_lose_context');
    if (lose) lose.loseContext();
    return { name };
  } catch (_) {
    return { name: '' };
  }
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const im = new Image();
    im.onload = () => resolve(im);
    im.onerror = () => reject(new Error('图片解码失败'));
    im.src = src;
  });
}

function ringsOf(geom) {
  if (!geom) return [];
  return geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates;
}

// 去掉闭合重复点并按步长抽稀（只影响渲染网格，不修改数据文件）
function decimateRing(ring, maxPts) {
  let pts = ring;
  const n = pts.length;
  if (n > 1 && pts[0][0] === pts[n - 1][0] && pts[0][1] === pts[n - 1][1]) pts = pts.slice(0, n - 1);
  if (pts.length < 3) return null;
  const step = Math.max(1, Math.ceil(pts.length / maxPts));
  const out = [];
  for (let i = 0; i < pts.length; i += step) out.push(pts[i]);
  return out.length >= 3 ? out : null;
}

export class World {
  constructor({ stage, canvas, labels, data, onPick, quality }) {
    this.qualityOpt = quality;
    this.stage = stage;
    this.canvas = canvas;
    this.labelsEl = labels;
    // 引线层：标签被挪开时用线指向图钉（位于标签层之下、画布之上）
    this.leaderSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    this.leaderSvg.setAttribute('class', 'leaders');
    this.leaderSvg.setAttribute('aria-hidden', 'true');
    labels.parentNode.insertBefore(this.leaderSvg, labels);
    this.data = data;
    this.onPick = onPick || (() => {});
    this.pins = [];
    this.pinById = new Map();
    this.lineMats = [];
    this.frame = 0;
    this.time = 0;
    this.width = 1; this.height = 1;
    this._pv = new THREE.Vector3();
    this._down = null;
    this._pa = { x: 0, y: 0, ok: false };
    this._pb = { x: 0, y: 0, ok: false };
    this.stats = {};
  }

  async init() {
    // 先探测显卡：软件渲染（SwiftShader/llvmpipe）下关闭多重采样并降低网格密度
    const probe = probeGPU();
    const soft = /swiftshader|llvmpipe|software|basic render/i.test(probe.name);
    const mobile = /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent);
    const q = this.qualityOpt || (soft ? 'low' : mobile ? 'mid' : 'high');
    this.quality = q;
    this.gpuName = probe.name;
    this.soft = soft;
    this.segX = q === 'low' ? (soft ? 220 : 340) : q === 'mid' ? 560 : CFG.segX;

    const renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: !soft, alpha: false, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, q === 'low' ? 1 : 2));
    renderer.setClearColor(0x06101c, 1);
    this.renderer = renderer;
    this.scene = new THREE.Scene();
    const bg = gradientTexture(4, 256, (g, w, h) => {
      const grd = g.createLinearGradient(0, 0, 0, h);
      grd.addColorStop(0, '#0d2138');
      grd.addColorStop(0.55, '#081626');
      grd.addColorStop(1, '#040a13');
      g.fillStyle = grd; g.fillRect(0, 0, w, h);
    });
    bg.colorSpace = THREE.SRGBColorSpace;
    this.scene.background = bg;

    this.camera = new THREE.PerspectiveCamera(CFG.fov, 1, 0.5, 700);
    this.controls = new MapControls(this.camera, this.canvas, { onUserInput: (kind, e) => this._userInput(kind, e) });

    this.scene.add(new THREE.HemisphereLight(0xcfe4ff, 0x16202c, 1.25));
    const dl = new THREE.DirectionalLight(0xffffff, 1.7);
    dl.position.set(-30, 60, -25);
    this.scene.add(dl);

    const [colorImg, heightImg, normalImg] = await Promise.all([
      loadImage(this.data.tex.color), loadImage(this.data.tex.height),
      this.data.tex.normal ? loadImage(this.data.tex.normal).catch(() => null) : Promise.resolve(null),
    ]);
    this._buildHeightGrid(heightImg);
    this._buildTerrain(colorImg, heightImg, normalImg);
    this._buildWater();
    this._buildLakes();
    this._buildParks();
    this._buildRivers();
    this._buildBorders();
    this._buildPins();
    this._buildPlaceLabels();

    this._ro = new ResizeObserver(() => this.resize());
    this._ro.observe(this.stage);
    this.resize();
    this._bindPointer();
    this.overview(true);
  }

  // ---------- 高程 ----------
  _buildHeightGrid(img) {
    const c = document.createElement('canvas');
    c.width = img.naturalWidth; c.height = img.naturalHeight;
    const g = c.getContext('2d', { willReadFrequently: true });
    g.drawImage(img, 0, 0);
    const px = g.getImageData(0, 0, c.width, c.height).data;
    this.hw = c.width; this.hh = c.height; this.hpx = px;
    this.segY = Math.round(this.segX * WORLD.h / WORLD.w);
    const sx = this.segX + 1, sy = this.segY + 1;
    const grid = new Float32Array(sx * sy);
    const w = this.hw, h = this.hh;
    const bil = (x, y, ch) => {
      const x0 = clamp(Math.floor(x), 0, w - 1), y0 = clamp(Math.floor(y), 0, h - 1);
      const x1 = Math.min(w - 1, x0 + 1), y1 = Math.min(h - 1, y0 + 1);
      const fx = clamp(x - x0, 0, 1), fy = clamp(y - y0, 0, 1);
      const a = px[(y0 * w + x0) * 4 + ch], b = px[(y0 * w + x1) * 4 + ch];
      const c2 = px[(y1 * w + x0) * 4 + ch], d = px[(y1 * w + x1) * 4 + ch];
      return (a * (1 - fx) + b * fx) * (1 - fy) + (c2 * (1 - fx) + d * fx) * fy;
    };
    for (let j = 0; j < sy; j++) {
      for (let i = 0; i < sx; i++) {
        const x = (i / this.segX) * w - 0.5, y = (j / this.segY) * h - 0.5;
        const R = bil(x, y, 0), G = bil(x, y, 1);
        grid[j * sx + i] = CFG.seaFloor + (G / 255) * (CFG.landBase - CFG.seaFloor) + (R / 255) * CFG.kElev;
      }
    }
    this.hgrid = grid;
  }

  // 与渲染网格三角剖分完全一致的高度查询，保证图钉/边界贴地不穿插
  heightAt(x, z) {
    const gx = clamp((x / WORLD.w + 0.5) * this.segX, 0, this.segX - 1e-6);
    const gy = clamp((z / WORLD.h + 0.5) * this.segY, 0, this.segY - 1e-6);
    const ix = Math.floor(gx), iy = Math.floor(gy);
    const fx = gx - ix, fy = gy - iy;
    const sx = this.segX + 1, g = this.hgrid;
    const a = g[iy * sx + ix], b = g[(iy + 1) * sx + ix], c = g[(iy + 1) * sx + ix + 1], d = g[iy * sx + ix + 1];
    return fx + fy <= 1 ? a + (d - a) * fx + (b - a) * fy : c + (b - c) * (1 - fx) + (d - c) * (1 - fy);
  }

  // ---------- 地形 ----------
  _buildTerrain(colorImg, heightImg, normalImg) {
    const sx = this.segX + 1, sy = this.segY + 1;
    const pos = new Float32Array(sx * sy * 3), uv = new Float32Array(sx * sy * 2);
    for (let j = 0; j < sy; j++) {
      for (let i = 0; i < sx; i++) {
        const k = j * sx + i;
        pos[k * 3] = (i / this.segX - 0.5) * WORLD.w;
        pos[k * 3 + 2] = (j / this.segY - 0.5) * WORLD.h;
        uv[k * 2] = i / this.segX;
        uv[k * 2 + 1] = 1 - j / this.segY;
      }
    }
    const idx = new Uint32Array(this.segX * this.segY * 6);
    let q = 0;
    for (let j = 0; j < this.segY; j++) {
      for (let i = 0; i < this.segX; i++) {
        const a = j * sx + i, b = a + sx, c = b + 1, d = a + 1;
        idx[q++] = a; idx[q++] = b; idx[q++] = d;
        idx[q++] = b; idx[q++] = c; idx[q++] = d;
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setIndex(new THREE.BufferAttribute(idx, 1));

    const colorTex = new THREE.Texture(colorImg);
    colorTex.needsUpdate = true;
    colorTex.colorSpace = THREE.NoColorSpace;
    colorTex.anisotropy = Math.min(8, this.renderer.capabilities.getMaxAnisotropy());
    colorTex.generateMipmaps = true;
    colorTex.minFilter = THREE.LinearMipmapLinearFilter;
    colorTex.magFilter = THREE.LinearFilter;

    const heightTex = new THREE.Texture(heightImg);
    heightTex.needsUpdate = true;
    heightTex.colorSpace = THREE.NoColorSpace;
    heightTex.generateMipmaps = false;
    heightTex.minFilter = THREE.LinearFilter;
    heightTex.magFilter = THREE.LinearFilter;
    this.heightTex = heightTex;
    this.texel = new THREE.Vector2(1 / this.hw, 1 / this.hh);

    // 法线贴图：R/G = 法线 x/z，B = 大尺度柔和阴影；没有它就退回顶点法线
    const normalTex = normalImg ? new THREE.Texture(normalImg) : null;
    if (normalTex) {
      normalTex.needsUpdate = true;
      normalTex.colorSpace = THREE.NoColorSpace;
      normalTex.anisotropy = colorTex.anisotropy;
      normalTex.generateMipmaps = true;
      normalTex.minFilter = THREE.LinearMipmapLinearFilter;
      normalTex.magFilter = THREE.LinearFilter;
    }

    const mat = new THREE.ShaderMaterial({
      uniforms: {
        uColor: { value: colorTex },
        uNormal: { value: normalTex },
        uHasNormal: { value: normalTex ? 1 : 0 },
        uHeight: { value: heightTex },
        uTexel: { value: this.texel },
        uK: { value: CFG.kElev },
        uLand: { value: CFG.landBase },
        uSea: { value: CFG.seaFloor },
        uWorld: { value: new THREE.Vector2(WORLD.w, WORLD.h) },
        uLightDir: { value: new THREE.Vector3(-0.52, 0.74, -0.43).normalize() },
      },
      vertexShader: `
        uniform sampler2D uHeight;
        uniform vec2 uTexel;
        uniform float uK;
        uniform float uLand;
        uniform float uSea;
        uniform vec2 uWorld;
        varying vec2 vUv;
        varying vec3 vN;
        varying float vLand;
        float elev(vec2 uv) { return texture2D(uHeight, uv).r; }
        void main() {
          vUv = uv;
          vec4 t = texture2D(uHeight, uv);
          float y = mix(uSea, uLand + t.r * uK, t.g);
          float sx = 2.0 * uTexel.x * uWorld.x;
          float sz = 2.0 * uTexel.y * uWorld.y;
          float dx = (elev(uv + vec2(uTexel.x, 0.0)) - elev(uv - vec2(uTexel.x, 0.0))) * uK / sx;
          float dz = (elev(uv - vec2(0.0, uTexel.y)) - elev(uv + vec2(0.0, uTexel.y))) * uK / sz;
          vN = normalize(vec3(-dx, 1.0, -dz));
          vLand = t.g;
          gl_Position = projectionMatrix * viewMatrix * vec4(position.x, y, position.z, 1.0);
        }`,
      fragmentShader: `
        uniform sampler2D uColor;
        uniform sampler2D uNormal;
        uniform float uHasNormal;
        uniform vec3 uLightDir;
        varying vec2 vUv;
        varying vec3 vN;
        varying float vLand;
        void main() {
          vec3 c = texture2D(uColor, vUv).rgb;
          float l;
          if (uHasNormal > 0.5) {
            vec4 nm = texture2D(uNormal, vUv);
            vec2 xz = nm.rg * 2.0 - 1.0;
            vec3 n = vec3(xz.x, sqrt(max(0.0, 1.0 - dot(xz, xz))), xz.y);
            float diff = max(dot(n, uLightDir), 0.0) / uLightDir.y;
            l = (0.55 + 0.42 * diff) * (0.70 + 0.40 * nm.b);
            l = mix(1.0, l, smoothstep(0.2, 0.8, vLand));
          } else {
            l = 0.76 + 0.34 * max(dot(normalize(vN), uLightDir), 0.0);
          }
          gl_FragColor = vec4(c * l, 1.0);
        }`,
      polygonOffset: true,
      polygonOffsetFactor: 1,
      polygonOffsetUnits: 1,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.frustumCulled = false;
    mesh.renderOrder = 0;
    this.scene.add(mesh);
    this.terrain = mesh;

    // 侧裙：把地形边缘封成一块“沙盘”
    const base = -2.4;
    const sp = [];
    const edge = (x0, z0, x1, z1) => {
      const n = Math.max(2, Math.round(Math.hypot(x1 - x0, z1 - z0) / (WORLD.w / this.segX)));
      for (let i = 0; i < n; i++) {
        const ax = x0 + (x1 - x0) * (i / n), az = z0 + (z1 - z0) * (i / n);
        const bx = x0 + (x1 - x0) * ((i + 1) / n), bz = z0 + (z1 - z0) * ((i + 1) / n);
        const ya = this.heightAt(ax, az), yb = this.heightAt(bx, bz);
        sp.push(ax, ya, az, bx, yb, bz, bx, base, bz, ax, ya, az, bx, base, bz, ax, base, az);
      }
    };
    const hw = WORLD.w / 2, hh = WORLD.h / 2;
    edge(-hw, -hh, hw, -hh); edge(hw, -hh, hw, hh); edge(hw, hh, -hw, hh); edge(-hw, hh, -hw, -hh);
    const sg = new THREE.BufferGeometry();
    sg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(sp), 3));
    const skirt = new THREE.Mesh(sg, new THREE.MeshBasicMaterial({ color: 0x0a1a2c, side: THREE.DoubleSide }));
    skirt.frustumCulled = false;
    this.scene.add(skirt);

    const glowTex = radialTexture(256, [[0, 'rgba(46,120,150,0.55)'], [0.35, 'rgba(26,70,104,0.32)'], [0.7, 'rgba(12,34,58,0.12)'], [1, 'rgba(0,0,0,0)']]);
    const basePlane = new THREE.Mesh(
      new THREE.PlaneGeometry(WORLD.w * 2.6, WORLD.h * 3.0),
      new THREE.MeshBasicMaterial({ map: glowTex, transparent: true, depthWrite: false }),
    );
    basePlane.rotation.x = -Math.PI / 2;
    basePlane.position.y = base - 0.02;
    basePlane.renderOrder = -1;
    this.scene.add(basePlane);
  }

  _buildWater() {
    const geo = new THREE.PlaneGeometry(WORLD.w, WORLD.h, 1, 1);
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime: { value: 0 }, uCam: { value: new THREE.Vector3() } },
      vertexShader: `
        varying vec3 vW;
        void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `
        uniform float uTime;
        uniform vec3 uCam;
        varying vec3 vW;
        void main() {
          vec2 p = vW.xz;
          float a = sin(p.x * 0.55 + uTime * 0.32) * sin(p.y * 0.47 - uTime * 0.26);
          float b = sin((p.x + p.y) * 0.85 + uTime * 0.45);
          float wv = clamp(a * 0.6 + b * 0.4, -1.0, 1.0) * 0.5 + 0.5;
          vec3 v = normalize(uCam - vW);
          float fres = pow(1.0 - clamp(v.y, 0.0, 1.0), 3.0);
          vec3 col = mix(vec3(0.08, 0.30, 0.44), vec3(0.42, 0.78, 0.94), wv * 0.30 + fres * 0.40);
          float alpha = 0.15 + 0.07 * wv + fres * 0.28;
          gl_FragColor = vec4(col, alpha);
        }`,
      transparent: true,
      depthWrite: false,
    });
    const water = new THREE.Mesh(geo, mat);
    water.rotation.x = -Math.PI / 2;
    water.position.y = 0;
    water.renderOrder = 1;
    this.scene.add(water);
    this.water = water;
  }

  // ---------- 贴地面要素材质（湖泊 / 公园）：顶点按真实高程贴地，避免漂浮或埋入地下 ----------
  _makeDrapedMat({ colorA, colorB, opacity, lift, flow = 1 }) {
    return new THREE.ShaderMaterial({
      uniforms: {
        uHeight: { value: this.heightTex },
        uK: { value: CFG.kElev }, uLand: { value: CFG.landBase }, uSea: { value: CFG.seaFloor },
        uLift: { value: lift }, uTime: { value: 0 }, uFlow: { value: flow },
        uA: { value: new THREE.Color(colorA) }, uB: { value: new THREE.Color(colorB) }, uOpacity: { value: opacity },
      },
      vertexShader: `
        uniform sampler2D uHeight; uniform float uK; uniform float uLand; uniform float uSea; uniform float uLift;
        varying vec2 vUv; varying vec3 vW;
        void main() {
          vUv = uv;
          vec4 t = texture2D(uHeight, uv);
          float y = mix(uSea, uLand + t.r * uK, t.g) + uLift;
          vW = vec3(position.x, y, position.z);
          gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0);
        }`,
      fragmentShader: `
        uniform vec3 uA; uniform vec3 uB; uniform float uOpacity; uniform float uTime; uniform float uFlow;
        varying vec2 vUv; varying vec3 vW;
        void main() {
          float wv = sin(vW.x * 1.7 + uTime * 0.5) * sin(vW.z * 1.9 - uTime * 0.4) * 0.5 + 0.5;
          float m = mix(0.5, wv, uFlow);
          vec3 c = mix(uA, uB, m * 0.6 + 0.12);
          gl_FragColor = vec4(c, uOpacity);
        }`,
      transparent: true, depthWrite: false, side: THREE.DoubleSide,
      polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    });
  }

  // 把真实多边形切成贴地网格：uv 直接由世界 x/z 映射回高度贴图
  _addDrapedPolygon(rings, mat, { maxRingPts = 160, maxHoles = 8 } = {}) {
    const toV2 = (ring) => ring.map(([lon, lat]) => { const [x, z] = ll2xz(lon, lat); return new THREE.Vector2(x, -z); });
    const ext = decimateRing(rings[0], maxRingPts);
    if (!ext) return null;
    const shape = new THREE.Shape(toV2(ext));
    let holes = 0;
    for (const hole of rings.slice(1).sort((a, b) => b.length - a.length)) {
      if (holes >= maxHoles) break;
      const h = decimateRing(hole, maxRingPts);
      if (!h) continue;
      shape.holes.push(new THREE.Path(toV2(h)));
      holes++;
    }
    const geo = new THREE.ShapeGeometry(shape);
    geo.rotateX(-Math.PI / 2); // 形状平面的 y 轴转到世界 -z，正好对应 lat 减小的方向
    const pos = geo.attributes.position;
    const uv = new Float32Array(pos.count * 2);
    for (let i = 0; i < pos.count; i++) {
      uv[i * 2] = pos.getX(i) / WORLD.w + 0.5;
      uv[i * 2 + 1] = 0.5 - pos.getZ(i) / WORLD.h;
    }
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    const mesh = new THREE.Mesh(geo, mat);
    mesh.frustumCulled = false;
    mesh.renderOrder = 2;
    this.scene.add(mesh);
    return mesh;
  }

  // ---------- 湖泊 / 水库：OpenFreeMap water 图层真实水面多边形 ----------
  _buildLakes() {
    this.lakeMat = this._makeDrapedMat({ colorA: 0x0b4a72, colorB: 0x57bdec, opacity: 0.9, lift: 0.045, flow: 1 });
    this.parkMat = this._makeDrapedMat({ colorA: 0x1c6b45, colorB: 0x58cf88, opacity: 0.24, lift: 0.06, flow: 0 });
    this.lakeMeshes = [];
    const lakes = (this.data.geo.lakes || []).filter((l) => l.rings && l.rings.length && l.rings[0].length >= 4);
    let rendered = 0, skipped = 0;
    for (const l of lakes) {
      if (l.area != null && l.area < 0.06) { skipped++; continue; }
      const m = this._addDrapedPolygon(l.rings, this.lakeMat, { maxRingPts: 150, maxHoles: 6 });
      if (m) { this.lakeMeshes.push(m); rendered++; } else skipped++;
    }
    this.stats.lakesTotal = lakes.length;
    this.stats.lakesRendered = rendered;
    this.stats.lakesSkipped = skipped;
  }

  // ---------- 公园：OpenFreeMap park 图层真实边界（面填充 + 轮廓） ----------
  _buildParks() {
    const parks = (this.data.geo.parks && this.data.geo.parks.polygons) || [];
    let rendered = 0;
    for (const p of parks) {
      if (!p.rings || !p.rings.length || p.rings[0].length < 4) continue;
      const m = this._addDrapedPolygon(p.rings, this.parkMat, { maxRingPts: 220, maxHoles: 4 });
      if (!m) continue;
      rendered++;
      const rings = p.rings.map((r) => { const d = decimateRing(r, 220); return d ? [...d, d[0]] : null; }).filter(Boolean);
      if (rings.length) this._drapedLine([rings], { color: 0x9af0b0, width: 1.1, opacity: 0.42, lift: 0.075 });
    }
    this.stats.parksTotal = parks.length;
    this.stats.parksRendered = rendered;
  }

  // ---------- 河流：贴地粗线，长边细分后逐点取地形高度 ----------
  _drapedLines(lines, { color, width, opacity, lift = 0.1, maxSeg = 0.35 }) {
    const pts = [];
    for (const line of lines) {
      let px = 0, pz = 0;
      for (let i = 0; i < line.length; i++) {
        const [x, z] = ll2xz(line[i][0], line[i][1]);
        if (i > 0) {
          const n = Math.max(1, Math.ceil(Math.hypot(x - px, z - pz) / maxSeg));
          for (let k = 0; k < n; k++) {
            const t0 = k / n, t1 = (k + 1) / n;
            const ax = px + (x - px) * t0, az = pz + (z - pz) * t0;
            const bx = px + (x - px) * t1, bz = pz + (z - pz) * t1;
            pts.push(ax, this.heightAt(ax, az) + lift, az, bx, this.heightAt(bx, bz) + lift, bz);
          }
        }
        px = x; pz = z;
      }
    }
    if (!pts.length) return null;
    const geo = new LineSegmentsGeometry();
    geo.setPositions(pts);
    const mat = new LineMaterial({ color, linewidth: width, transparent: true, opacity, depthWrite: false });
    mat.resolution.set(this.width, this.height);
    this.lineMats.push(mat);
    const seg = new LineSegments2(geo, mat);
    seg.frustumCulled = false;
    seg.renderOrder = 2;
    this.scene.add(seg);
    return seg;
  }

  _buildRivers() {
    this.riverLines = [];
    // 干流 / 大支流 / 小支流（tier 来自真实河段长度分级）
    for (const [tier, width, opacity] of [[1, 2.5, 0.95], [2, 1.65, 0.76], [3, 1.1, 0.5]]) {
      const lines = (this.data.geo.rivers || []).filter((r) => r.tier === tier).flatMap((r) => r.lines);
      const l = this._drapedLines(lines, { color: 0x62cdf4, width, opacity, lift: 0.09 });
      if (l) this.riverLines.push(l);
    }
    this.stats.rivers = (this.data.geo.rivers || []).length;
  }

  // ---------- 边界线 ----------
  _drapedLine(rings, { color, width, opacity, lift = 0.14 }) {
    // 每个环拆成独立线段，避免不同环（岛屿等）之间被连线
    const pts = [];
    for (const poly of rings) {
      for (const ring of poly) {
        for (let i = 0; i + 1 < ring.length; i++) {
          const [x0, z0] = ll2xz(ring[i][0], ring[i][1]);
          const [x1, z1] = ll2xz(ring[i + 1][0], ring[i + 1][1]);
          pts.push(x0, this.heightAt(x0, z0) + lift, z0, x1, this.heightAt(x1, z1) + lift, z1);
        }
      }
    }
    if (!pts.length) return null;
    const geo = new LineSegmentsGeometry();
    geo.setPositions(pts);
    const mat = new LineMaterial({ color, linewidth: width, transparent: true, opacity, depthWrite: false });
    mat.resolution.set(this.width, this.height);
    this.lineMats.push(mat);
    const line = new LineSegments2(geo, mat);
    line.frustumCulled = false;
    line.renderOrder = 2;
    this.scene.add(line);
    return line;
  }

  _buildBorders() {
    const geo = this.data.geo;
    for (const c of geo.cities) {
      this._drapedLine(ringsOf(c.geometry), { color: 0xc8f1ff, width: 1.1, opacity: 0.32 });
    }
    this._drapedLine(ringsOf(geo.outline), { color: 0xf2fdff, width: 2.0, opacity: 0.72, lift: 0.18 });
  }

  // ---------- 图钉 ----------
  _makeRing(segs, color, width) {
    const geo = new LineGeometry();
    geo.setPositions(new Float32Array((segs + 1) * 3));
    const mat = new LineMaterial({ color, linewidth: width, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    mat.resolution.set(this.width, this.height);
    this.lineMats.push(mat);
    const line = new Line2(geo, mat);
    line.frustumCulled = false;
    line.renderOrder = 4;
    line.visible = false;
    this.scene.add(line);
    return { line, geo, mat, segs, arr: geo.attributes.instanceStart.data.array };
  }

  _updateRing(ring, cx, cz, radius, opacity) {
    const { arr, segs } = ring;
    for (let i = 0; i < segs; i++) {
      const a0 = (i / segs) * Math.PI * 2, a1 = ((i + 1) / segs) * Math.PI * 2;
      const x0 = cx + Math.cos(a0) * radius, z0 = cz + Math.sin(a0) * radius;
      const x1 = cx + Math.cos(a1) * radius, z1 = cz + Math.sin(a1) * radius;
      const o = i * 6;
      arr[o] = x0; arr[o + 1] = this.heightAt(x0, z0) + 0.1; arr[o + 2] = z0;
      arr[o + 3] = x1; arr[o + 4] = this.heightAt(x1, z1) + 0.1; arr[o + 5] = z1;
    }
    ring.geo.attributes.instanceStart.data.needsUpdate = true;
    ring.mat.opacity = opacity;
  }

  _buildPins() {
    const glow = radialTexture(128, [[0, 'rgba(255,255,255,1)'], [0.22, 'rgba(255,255,255,0.55)'], [0.55, 'rgba(255,255,255,0.13)'], [1, 'rgba(255,255,255,0)']]);
    const coreTex = radialTexture(128, [[0, 'rgba(255,255,255,1)'], [0.2, 'rgba(255,255,255,0.92)'], [0.5, 'rgba(255,255,255,0.22)'], [1, 'rgba(255,255,255,0)']]);
    const beamGeo = new THREE.CylinderGeometry(0.03, 0.2, 13, 20, 1, true);
    beamGeo.translate(0, 6.5, 0);

    for (const stop of this.data.stops) {
      const tier = TIERS[stop.tier];
      const [x, z] = ll2xz(stop.lon, stop.lat);
      const y0 = this.heightAt(x, z);
      const color = new THREE.Color(tier.color);
      const g = new THREE.Group();
      g.position.set(x, y0, z);

      const stemGeo = new THREE.CylinderGeometry(tier.radius * 0.2, tier.radius * 0.44, tier.height, 28, 1, false);
      stemGeo.translate(0, tier.height / 2, 0);
      const stem = new THREE.Mesh(stemGeo, new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.3, roughness: 0.4, metalness: 0.15 }));
      const head = new THREE.Mesh(
        new THREE.SphereGeometry(tier.radius, 40, 28),
        new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.42, roughness: 0.25, metalness: 0.1 }),
      );
      head.position.y = tier.height;
      g.add(stem, head);

      const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0.34 }));
      halo.position.y = tier.height;
      halo.renderOrder = 5;
      const core = new THREE.Sprite(new THREE.SpriteMaterial({ map: coreTex, color: color.clone().lerp(new THREE.Color(0xffffff), 0.6), blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false, transparent: true, opacity: 0 }));
      core.position.y = tier.height;
      core.renderOrder = 6;
      const beam = new THREE.Mesh(beamGeo, new THREE.ShaderMaterial({
        uniforms: { uColor: { value: color.clone() }, uAlpha: { value: 0 } },
        vertexShader: 'varying float vY; void main(){ vY = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
        fragmentShader: 'uniform vec3 uColor; uniform float uAlpha; varying float vY; void main(){ float a = pow(1.0 - vY, 1.7) * uAlpha; gl_FragColor = vec4(uColor, a); }',
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      }));
      beam.renderOrder = 5;
      beam.visible = false;
      g.add(halo, core, beam);

      let torus = null;
      if (stop.tier === 'S') {
        const tg = new THREE.TorusGeometry(tier.radius * 1.6, 0.05, 12, 72);
        tg.rotateX(Math.PI / 2);
        torus = new THREE.Mesh(tg, new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.3, depthWrite: false }));
        torus.position.y = tier.height;
        torus.renderOrder = 5;
        g.add(torus);
      }
      this.scene.add(g);

      const baseRing = this._makeRing(64, color.getHex(), 1.6);
      this._updateRing(baseRing, x, z, tier.radius * 1.7, 0.55);
      baseRing.line.visible = true;
      const rings = [0, 1, 2].map(() => this._makeRing(72, color.getHex(), 2.4));

      const label = document.createElement('button');
      label.type = 'button';
      label.className = 'pin-label tier-' + tier.key;
      label.dataset.pin = stop.id;
      label.innerHTML = '<i class="pl-dot"></i><span class="pl-name"></span><b class="pl-tier"></b>';
      label.querySelector('.pl-name').textContent = stop.name;
      label.querySelector('.pl-tier').textContent = tier.key;
      label.style.opacity = '0';
      label.tabIndex = -1;
      label.addEventListener('click', (e) => { e.stopPropagation(); this.onPick(stop.id); });
      label.addEventListener('pointerenter', () => this.setHover(stop.id));
      label.addEventListener('pointerleave', () => this.setHover(null));
      this.labelsEl.appendChild(label);

      const NS = 'http://www.w3.org/2000/svg';
      const leader = document.createElementNS(NS, 'path');
      leader.setAttribute('class', 'leader tier-' + tier.key);
      leader.style.opacity = '0';
      this.leaderSvg.appendChild(leader);
      const leaderDot = document.createElementNS(NS, 'circle');
      leaderDot.setAttribute('class', 'leader-dot tier-' + tier.key);
      leaderDot.setAttribute('r', '2.6');
      leaderDot.style.opacity = '0';
      this.leaderSvg.appendChild(leaderDot);

      const pin = {
        id: stop.id, stop, tier, x, z, y0, group: g, stem, head, halo, core, beam, torus, baseRing, rings, label, leader, leaderDot,
        lw: 0, lh: 0, _wx: 0, _wy: 0, _lx: 0, _ly: 0, _placed: false, _want: false, _lx0: 0, _ly0: 0,
        act: 0, actTarget: 0, hover: 0, hovered: false, labelShown: false,
        headWorld: new THREE.Vector3(x, y0 + tier.height, z),
        labelWorld: new THREE.Vector3(x, y0 + tier.height + tier.radius + 0.32, z),
        baseWorld: new THREE.Vector3(x, y0, z),
        sh: { x: 0, y: 0, ok: false }, sb: { x: 0, y: 0, ok: false }, sl: { x: 0, y: 0, ok: false }, headPx: 10,
      };
      this.pins.push(pin);
      this.pinById.set(stop.id, pin);
    }
  }

  _buildPlaceLabels() {
    this.placeLabels = [];
    const add = (text, lon, lat, cls, extra = {}) => {
      const el = document.createElement('div');
      el.className = 'place-label ' + cls;
      el.style.opacity = '0'; // 首次布局前先藏起来，否则尚未定位的标签会堆在坐标原点
      el.textContent = text;
      if (extra.sub) {
        const em = document.createElement('em');
        em.textContent = extra.sub;
        el.appendChild(em);
      }
      this.labelsEl.appendChild(el);
      const [x, z] = ll2xz(lon, lat);
      this.placeLabels.push({ el, world: new THREE.Vector3(x, this.heightAt(x, z) + 0.45, z), s: { x: 0, y: 0, ok: false }, shown: false, cls, lw: 0, lh: 0, ...extra });
    };
    const geo = this.data.geo;
    // 1) 21 个地级市（独立 DataV 边界 centroid）
    const cityNames = new Set();
    for (const c of geo.cities) {
      const nm = c.name.replace(/市$/, '');
      cityNames.add(nm);
      add(nm, c.centroid[0], c.centroid[1], 'city');
    }
    // 2) OpenFreeMap place 图层：真实城镇 / 街道 / 村庄地名（跳过已由市界覆盖的地级市）
    for (const p of geo.places || []) {
      const norm = String(p.name).replace(/市$/, '');
      if (cityNames.has(norm)) continue;
      const cls = p.class === 'city' ? 'cityO' : p.class === 'town' ? 'town'
        : (p.class === 'suburb' || p.class === 'quarter' || p.class === 'borough') ? 'suburb' : 'village';
      add(p.name, p.lon, p.lat, cls, { rank: p.rank || 99 });
    }
    // 3) OpenFreeMap mountain_peak 图层：含实测高程的山峰（按高程排序优先）
    for (const p of geo.peaks || []) {
      if (p.ele == null) continue;
      add(p.name, p.lon, p.lat, 'peak', { sub: Math.round(p.ele) + 'm', rank: -p.ele });
    }
    // 4) 湖泊 / 水库（water 面 + water_name 注记）
    const namedLakes = new Set();
    (geo.lakes || []).forEach((l, i) => {
      if (!l.name || namedLakes.has(l.name)) return;
      namedLakes.add(l.name);
      add(l.name, l.lng, l.lat, 'lake', { rank: i });
    });
    const seenLakeLabel = new Set(namedLakes);
    for (const l of geo.lakeLabels || []) {
      if (seenLakeLabel.has(l.text)) continue;
      seenLakeLabel.add(l.text);
      add(l.text, l.lng, l.lat, 'lake', { rank: 30 + seenLakeLabel.size });
    }
    // 5) water_name 其他水体（海湾、海峡等；lake 已并入上面）
    const seenWater = new Set();
    for (const w of geo.waterLabels || []) {
      if (w.class === 'lake' || w.class === 'river') continue;
      if (seenWater.has(w.name)) continue;
      seenWater.add(w.name);
      add(w.name, w.lon, w.lat, 'water');
    }
    // 6) water_name / waterway 河名（沿河道方向排布）
    for (const l of geo.riverLabels || []) {
      const [ax, az] = ll2xz(l.a[0], l.a[1]), [bx, bz] = ll2xz(l.b[0], l.b[1]);
      add(l.text, l.lng, l.lat, 'river', { tier: l.tier, ax, az, bx, bz });
    }
    // 7) park 图层：真实公园 / 保护区名称
    const seenPark = new Set();
    const parkPolys = ((geo.parks && geo.parks.polygons) || []).slice().sort((a, b) => (b.area || 0) - (a.area || 0));
    parkPolys.forEach((p, i) => {
      if (!p.name || seenPark.has(p.name)) return;
      seenPark.add(p.name);
      add(p.name, p.lng, p.lat, 'park', { rank: i });
    });
    for (const p of (geo.parks && geo.parks.points) || []) {
      if (!p.name || seenPark.has(p.name)) continue;
      seenPark.add(p.name);
      add(p.name, p.lon, p.lat, 'park', { rank: 80 });
    }
    // 避让优先级：城市 > 山峰/湖泊 > 水体/河名 > 公园/县级市 > 镇 > 街道 > 村
    const order = { city: 0, peak: 1, lake: 1, water: 2, river: 2, park: 3, cityO: 3, town: 4, suburb: 5, village: 6 };
    this.placeLabels.sort((a, b) => (order[a.cls] - order[b.cls]) || ((a.tier || 0) - (b.tier || 0)) || ((a.rank ?? 0) - (b.rank ?? 0)));
    this.stats.placeLabelsTotal = this.placeLabels.length;
    this.stats.placeLabelClasses = {};
    for (const pl of this.placeLabels) this.stats.placeLabelClasses[pl.cls] = (this.stats.placeLabelClasses[pl.cls] || 0) + 1;
  }

  // ---------- 交互 ----------
  _bindPointer() {
    const c = this.canvas;
    c.addEventListener('pointerdown', (e) => { this._down = { x: e.clientX, y: e.clientY, t: performance.now(), moved: false }; });
    c.addEventListener('pointermove', (e) => {
      if (this._down && Math.hypot(e.clientX - this._down.x, e.clientY - this._down.y) > 5) this._down.moved = true;
      if (this.controls.dragging) return;
      const p = this.pick(e.clientX, e.clientY);
      this.setHover(p ? p.id : null);
      c.style.cursor = p ? 'pointer' : 'grab';
    });
    c.addEventListener('pointerup', (e) => {
      const d = this._down;
      this._down = null;
      if (!d || d.moved || performance.now() - d.t > 600 || e.button !== 0) return;
      const p = this.pick(e.clientX, e.clientY);
      if (p) this.onPick(p.id);
    });
    c.addEventListener('pointerleave', () => this.setHover(null));
  }

  _userInput(kind) {
    if (this.onUserInput) this.onUserInput(kind);
  }

  _project(v, out) {
    const p = this._pv.copy(v).project(this.camera);
    out.x = (p.x * 0.5 + 0.5) * this.width;
    out.y = (-p.y * 0.5 + 0.5) * this.height;
    const inFrustum = p.z > -1 && p.z < 1 && Math.abs(p.x) < 1.25 && Math.abs(p.y) < 1.25;
    out.ok = inFrustum;
    return out;
  }

  // 拾取：优先命中钉头（真实可见的针头），其次命中针柱线段；避免密集区被相邻针柱抢走真实点击
  pick(clientX, clientY) {
    const r = this.canvas.getBoundingClientRect();
    const x = clientX - r.left, y = clientY - r.top;
    let best = null, bestD = Infinity;
    for (const pin of this.pins) {
      if (!pin.sh.ok) continue;
      const d = Math.hypot(x - pin.sh.x, y - pin.sh.y);
      const hit = Math.max(7, Math.min(13, pin.headPx * 0.85));
      if (d <= hit && d < bestD) { best = pin; bestD = d; }
    }
    if (best) return best;
    bestD = Infinity;
    for (const pin of this.pins) {
      if (!pin.sh.ok) continue;
      const ax = pin.sb.x, ay = pin.sb.y, bx = pin.sh.x, by = pin.sh.y;
      const vx = bx - ax, vy = by - ay;
      const len2 = vx * vx + vy * vy;
      let t = len2 > 0 ? ((x - ax) * vx + (y - ay) * vy) / len2 : 0;
      t = clamp(t, 0, 1);
      const d = Math.hypot(x - (ax + vx * t), y - (ay + vy * t));
      const hit = Math.max(16, pin.headPx + 8);
      if (d < hit && d < bestD) { best = pin; bestD = d; }
    }
    return best;
  }

  setHover(id) {
    for (const p of this.pins) p.hovered = p.id === id;
  }

  setActive(id) {
    for (const p of this.pins) {
      const on = p.id === id;
      p.actTarget = on ? 1 : 0;
      p.label.classList.toggle('is-active', on);
      p.label.tabIndex = on ? 0 : -1;
      p.lw = 0; // 激活后字重变化，重新量取标签尺寸
      p.label.style.zIndex = on ? '60' : String(30 - p.tier.order * 10);
    }
    this.activeId = id;
  }

  // ---------- 视角 ----------
  overview(snap = false) {
    const aspect = this.width / this.height;
    const tanV = Math.tan(THREE.MathUtils.degToRad(CFG.fov) / 2);
    const phi = 0.72;
    const needW = (WORLD.w * 0.54) / (tanV * aspect);
    const needH = (WORLD.h * Math.cos(phi) * 0.60 + 3) / tanV;
    const view = { tx: 0, ty: 0, tz: 1.5, theta: 0, phi, dist: clamp(Math.max(needW, needH), 40, 330) };
    if (snap) { Object.assign(this.controls.cur, view); Object.assign(this.controls.goal, view); this.controls.tween = null; this.controls.apply(); }
    else this.controls.flyTo(view, 1.6);
    return view;
  }

  focusView(id) {
    const p = this.pinById.get(id);
    if (!p) return null;
    const idx = this.pins.indexOf(p);
    const swing = ((idx * 37) % 7 - 3) * 0.075;
    return {
      tx: p.x, ty: p.y0 + p.tier.height * 0.6, tz: p.z,
      dist: 22 + p.tier.height * 2.6,
      phi: 0.96,
      theta: swing,
    };
  }

  resize() {
    const w = this.stage.clientWidth, h = this.stage.clientHeight;
    if (!w || !h) return;
    this.width = w; this.height = h;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, this.quality === 'low' ? 1 : 2));
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    for (const m of this.lineMats) m.resolution.set(w, h);
  }

  // ---------- 每帧 ----------
  update(dt) {
    if (!this.frozen) this.time += dt;
    const time = this.time;
    this.controls.update(dt);
    const cam = this.camera;
    const tanHalf = Math.tan(THREE.MathUtils.degToRad(CFG.fov) / 2);

    for (const pin of this.pins) {
      const k = 1 - Math.exp(-dt * 7);
      pin.act += (pin.actTarget - pin.act) * k;
      if (Math.abs(pin.actTarget - pin.act) < 0.003) pin.act = pin.actTarget;
      pin.hover += ((pin.hovered ? 1 : 0) - pin.hover) * (1 - Math.exp(-dt * 14));
      const a = pin.act, hv = pin.hover;
      const pulse = Math.sin(time * 3.0);
      pin.head.material.emissiveIntensity = 0.42 + a * 1.55 + hv * 0.3 + a * pulse * 0.16;
      pin.head.scale.setScalar(1 + a * 0.2 + hv * 0.12);
      pin.stem.material.emissiveIntensity = 0.3 + a * 0.85 + hv * 0.15;
      const dist = cam.position.distanceTo(pin.headWorld);
      const worldPerPx = (2 * dist * tanHalf) / this.height;
      const hs = Math.max(pin.tier.radius * (3.8 + a * 3.8 + a * pulse * 0.5), 11 * worldPerPx);
      pin.halo.scale.set(hs, hs, 1);
      pin.halo.material.opacity = 0.32 + a * 0.42 + hv * 0.15;
      const cs = Math.max(pin.tier.radius * (1.9 + a * 1.3), 6 * worldPerPx);
      pin.core.scale.set(cs, cs, 1);
      pin.core.material.opacity = a * 0.6;
      pin.beam.material.uniforms.uAlpha.value = a * 0.6;
      pin.beam.visible = a > 0.01;
      pin.core.visible = a > 0.01;
      if (pin.torus) {
        pin.torus.rotation.z += (this.frozen ? 0 : dt) * (0.35 + a * 1.5);
        pin.torus.material.opacity = 0.3 + a * 0.7;
        pin.torus.scale.setScalar(1 + a * 0.25);
      }
      const on = a > 0.01;
      for (let i = 0; i < 3; i++) {
        const r = pin.rings[i];
        r.line.visible = on;
        if (on) {
          const ph = (time * 0.5 + i / 3) % 1;
          this._updateRing(r, pin.x, pin.z, 0.5 + ph * (2.4 + pin.tier.radius * 2.2), a * Math.pow(1 - ph, 1.4) * 0.9);
        }
      }
      this._project(pin.headWorld, pin.sh);
      this._project(pin.baseWorld, pin.sb);
      this._project(pin.labelWorld, pin.sl);
      pin.headPx = pin.tier.radius / worldPerPx;
    }

    this.water.material.uniforms.uTime.value = time;
    this.water.material.uniforms.uCam.value.copy(cam.position);
    this.lakeMat.uniforms.uTime.value = time;

    // 图钉标签：远景只显示 S 级，拉近后依次显示 A、B 级；当前站始终显示
    const dist = this.controls.cur.dist;
    const minTier = dist > 64 ? 0 : dist > 38 ? 1 : 2;
    for (const pin of this.pins) {
      // 只在图钉位于视口内时显示标签；屏幕外的图钉不显示，避免引线指向看不见的锚点
      pin._want = pin.sl.ok && pin.sl.x >= 12 && pin.sl.x <= this.width - 12 && pin.sl.y >= 36 && pin.sl.y <= this.height - 12
        && (pin.actTarget > 0.5 || pin.tier.order <= minTier);
    }
    const placed = this._layoutLabels();
    // 按缩放距离决定哪些地名出现：远景只有城市与干流，拉近后依次出现名山、湖泊、支流、城镇
    const want = (pl) => {
      switch (pl.cls) {
        case 'city': return dist > 14;
        case 'peak': return dist < 108;
        case 'lake': return (pl.rank || 0) < 12 ? dist < 108 : dist < 62;
        case 'water': return dist < 84;
        case 'park': return dist < 58;
        case 'river': return pl.tier === 1 ? dist < 160 : pl.tier === 2 ? dist < 78 : dist < 44;
        case 'cityO': return dist < 64;
        case 'town': return dist < 46;
        case 'suburb': return dist < 32;
        default: return dist < 20;
      }
    };
    const hitR = (r, o, gap) => r.x < o.x + o.w + gap && r.x + r.w + gap > o.x && r.y < o.y + o.h + gap && r.y + r.h + gap > o.y;
    for (const pl of this.placeLabels) {
      this._project(pl.world, pl.s);
      if (pl.cls === 'river') {
        // 河名沿河道方向排布：取两端点的屏幕方向，并归一到从左往右读
        this._project({ x: pl.ax, y: pl.world.y, z: pl.az }, this._pa);
        this._project({ x: pl.bx, y: pl.world.y, z: pl.bz }, this._pb);
        const ang = Math.atan2(this._pb.y - this._pa.y, this._pb.x - this._pa.x);
        pl.angle = ang > Math.PI / 2 ? ang - Math.PI : ang < -Math.PI / 2 ? ang + Math.PI : ang;
      }
      let show = pl.s.ok && want(pl) && pl.s.x > -20 && pl.s.x < this.width + 20 && pl.s.y > -10 && pl.s.y < this.height + 10;
      if (show) {
        if (!pl.lw) { pl.lw = pl.el.offsetWidth || 40; pl.lh = pl.el.offsetHeight || 16; }
        const c = Math.abs(Math.cos(pl.angle || 0)), sn = Math.abs(Math.sin(pl.angle || 0));
        const w = pl.lw, h = pl.lh;
        const r = { x: pl.s.x - (w * c + h * sn) / 2, y: pl.s.y - (w * sn + h * c) / 2, w: w * c + h * sn, h: w * sn + h * c };
        if (r.x < 4 || r.x + r.w > this.width - 4 || r.y < 4 || r.y + r.h > this.height - 4) show = false;
        if (show && placed.some((o) => hitR(r, o, 3))) show = false;
        if (show) placed.push(r);
      }
      if (show !== pl.shown) { pl.shown = show; pl.el.style.opacity = show ? '1' : '0'; }
      if (show) {
        const rot = pl.angle ? ' rotate(' + (pl.angle * 180 / Math.PI).toFixed(1) + 'deg)' : '';
        pl.el.style.transform = 'translate3d(' + pl.s.x.toFixed(2) + 'px,' + pl.s.y.toFixed(2) + 'px,0) translate(-50%,-50%)' + rot;
      }
    }

    this.renderer.render(this.scene, cam);
    this.frame++;
  }

  // 标签布局：自动避让堆叠，被挪开的标签用引线指向图钉
  _layoutLabels() {
    const W = this.width, H = this.height, M = 8, GAP = 5;
    const placed = [];
    // 先把 HUD（图例、工具栏、导览条、展开按钮、免责声明）当作障碍，避免标签被它们盖住
    const sr = this.stage.getBoundingClientRect();
    const hudSel = ['#legend', '.tools', '.tour', '#btn-expand', '#page-notice'];
    for (const sel of hudSel) {
      const el = document.querySelector(sel);
      if (!el || el.hidden) continue;
      const r = el.getBoundingClientRect();
      if (r.width > 4 && r.height > 4) placed.push({ x: r.left - sr.left - 6, y: r.top - sr.top - 6, w: r.width + 12, h: r.height + 12, hud: true });
    }
    const shown = [];
    for (const p of this.pins) {
      p._placed = false;
      if (!p._want) continue;
      if (!p.lw) { p.lw = p.label.offsetWidth; p.lh = p.label.offsetHeight; }
      if (!p.lw || !p.lh) { p._want = false; continue; } // 尚未完成布局的标签先跳过，下一帧再量取
      shown.push(p);
    }
    // 优先级：当前站 > 高等级 > 屏幕更靠下（离视点更近）
    shown.sort((a, b) => (b.actTarget - a.actTarget) || (a.tier.order - b.tier.order) || (b.sl.y - a.sl.y) || (a.sl.x - b.sl.x));
    const heads = [];
    for (const p of this.pins) if (p.sh.ok) heads.push({ p, x: p.sh.x - 12, y: p.sh.y - 12, w: 24, h: 24 });
    const hit = (r, o, gap) => r.x < o.x + o.w + gap && r.x + r.w + gap > o.x && r.y < o.y + o.h + gap && r.y + r.h + gap > o.y;
    for (const p of shown) {
      const w = p.lw, h = p.lh;
      // 图钉/锚点在屏幕外时，先夹到可视边缘（保留边缘锚点，用引线指回去），绝不与其它标签重叠
      const ax = clamp(p.sl.x, M + w / 2 + 10, W - M - w / 2 - 10);
      const ay = clamp(p.sl.y - 5, M + h + 10, H - M - 10);
      p._edge = Math.abs(ax - p.sl.x) > 1 || Math.abs(ay - (p.sl.y - 5)) > 1;
      const dx1 = w / 2 + 24, dx2 = w / 2 + 32, step = h + 2;
      // 候选：正上方 → 稍微上移 → 左右侧的多个高度 → 正下方（密集区允许引线指向上方的图钉）
      const cands = [
        [0, 0], [0, -step], [-dx1, -h * 0.2], [dx1, -h * 0.2],
        [0, -step * 2], [-dx1, -step], [dx1, -step],
        [-dx2, 0], [dx2, 0], [0, -step * 3], [-dx1, -step * 2], [dx1, -step * 2],
        [-dx1, step], [dx1, step], [0, step], [0, h + 12], [-dx2, -step], [dx2, -step],
      ];
      // 兜底取重叠面积最小者（压在界面上按 4 倍计），比直接落回默认位置更不容易叠字
      const area = (r, o, gap) => Math.max(0, Math.min(r.x + r.w, o.x + o.w + gap) - Math.max(r.x, o.x - gap)) * Math.max(0, Math.min(r.y + r.h, o.y + o.h + gap) - Math.max(r.y, o.y - gap));
      let best = null, fallback = null, overlap = null, bestCost = Infinity;
      for (const [dx, dy] of cands) {
        const r = { x: ax + dx - w / 2, y: ay + dy - h, w, h };
        if (r.x < M || r.x + r.w > W - M || r.y < M || r.y + r.h > H - M) continue;
        let cost = 0;
        for (const o of placed) if (hit(r, o, GAP)) cost += area(r, o, GAP) * (o.hud ? 4 : 1);
        if (cost < 1e-6) {
          // 不遮住别的图钉头部；实在找不到才退回允许覆盖头部，但绝不隐藏标签
          if (heads.some((hd) => hd.p !== p && hit(r, hd, 0))) { if (!fallback) fallback = r; continue; }
          best = r; break;
        }
        if (cost < bestCost) { bestCost = cost; overlap = r; }
      }
      if (!best) best = fallback || overlap || { x: clamp(ax - w / 2, M, W - M - w), y: clamp(ay - h, M, H - M - h), w, h };
      p._placed = true;
      p._lx0 = ax - w / 2; p._ly0 = ay - h;
      p._lx = best.x; p._ly = best.y;
      placed.push(best);
      const moved = p._edge || Math.abs(best.x - p._lx0) > 6 || Math.abs(best.y - p._ly0) > 6;
      if (moved) {
        const left = best.x, right = best.x + w, top = best.y, bot = best.y + h;
        // 引线指向图钉头部（比标签锚点更贴近真实位置）；密集区标签可能被挪到钉头下方，此时正向/反向画线都成立
        const ex = p.sh.ok ? p.sh.x : p.sl.x, ey = p.sh.ok ? p.sh.y : p.sl.y;
        const cx = left + w / 2;
        let sx, sy;
        if (ey >= bot) { sx = ex >= cx + 6 ? right : ex <= cx - 6 ? left : cx; sy = bot; }
        else if (ey <= top) { sx = ex >= cx + 6 ? right : ex <= cx - 6 ? left : cx; sy = top; }
        else { sx = ex < left ? left : right; sy = clamp(ey, top + 5, bot - 5); }
        const dx = ex - sx, dy = ey - sy;
        if (!p._edge && (Math.hypot(dx, dy) < 7 || (p.sh.ok && p.sh.y < bot && p.sh.y > top && Math.abs(p.sh.x - sx) < 2))) {
          p.leader.style.opacity = '0'; p.leaderDot.style.opacity = '0'; // 极短或重合时不画线，避免杂点
        } else {
          p.leader.setAttribute('d', 'M' + sx.toFixed(1) + ' ' + sy.toFixed(1) + 'L' + ex.toFixed(1) + ' ' + ey.toFixed(1));
          p.leaderDot.setAttribute('cx', ex.toFixed(1));
          p.leaderDot.setAttribute('cy', ey.toFixed(1));
          p.leader.style.opacity = (0.5 + p.act * 0.45).toFixed(2);
          p.leaderDot.style.opacity = (0.75 + p.act * 0.25).toFixed(2);
        }
      } else {
        p.leader.style.opacity = '0';
        p.leaderDot.style.opacity = '0';
      }
    }
    for (const p of this.pins) {
      p.dbg = { ax: p.sl.x, ay: p.sl.y - 5, lx: p._lx, ly: p._ly, w: p.lw, h: p.lh, placed: p._placed, want: p._want };
      const vis = p._want && p._placed;
      if (vis !== p.labelShown) {
        p.labelShown = vis;
        p.label.style.opacity = vis ? '1' : '0';
        p.label.style.pointerEvents = vis ? 'auto' : 'none';
      }
      if (vis) p.label.style.transform = 'translate3d(' + p._lx.toFixed(2) + 'px,' + p._ly.toFixed(2) + 'px,0)';
      if (!vis) { p.leader.style.opacity = '0'; p.leaderDot.style.opacity = '0'; }
    }
    this._lastPlaced = placed;
    return placed;
  }

  // ---------- 调试/核验接口 ----------
  pinDebug(id) {
    const p = this.pinById.get(id);
    if (!p) return null;
    return {
      id: p.id, tier: p.tier.key, x: p.x, z: p.z, y0: p.y0,
      act: +p.act.toFixed(3), actTarget: p.actTarget,
      hovered: p.hovered, hover: +p.hover.toFixed(3),
      headEmissive: +p.head.material.emissiveIntensity.toFixed(3),
      haloOpacity: +p.halo.material.opacity.toFixed(3), coreOpacity: +p.core.material.opacity.toFixed(3),
      beamAlpha: +p.beam.material.uniforms.uAlpha.value.toFixed(3),
      rings: p.rings.map((r) => +r.mat.opacity.toFixed(3)),
      headScreen: { x: +p.sh.x.toFixed(2), y: +p.sh.y.toFixed(2), ok: p.sh.ok },
      baseScreen: { x: +p.sb.x.toFixed(2), y: +p.sb.y.toFixed(2), ok: p.sb.ok },
      labelScreen: { x: +p.sl.x.toFixed(2), y: +p.sl.y.toFixed(2), ok: p.sl.ok },
      labelShown: p.labelShown, labelActive: p.label.classList.contains('is-active'),
      activeId: this.activeId || null,
      headPx: +p.headPx.toFixed(2),
      inView: p.sh.ok && p.sh.x > 0 && p.sh.x < this.width && p.sh.y > 0 && p.sh.y < this.height,
    };
  }
}
