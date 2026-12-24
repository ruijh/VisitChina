// 入口：装配江苏 3D 场景、导览状态机、渲染循环
import * as THREE from 'three';
import { buildWorld } from './world.js';
import { createControls } from './controls.js';
import { createUI } from './ui.js';
import { project } from './geo.js';

const DATA = window.__JIANGSU_DATA__;
const OVERVIEW = { theta: -0.3, phi: 0.86 }; // 总览视角

function fail(msg) {
  const el = document.getElementById('toast');
  if (el) { el.textContent = msg; el.classList.add('show'); }
  console.error(msg);
}

// 探测显卡：软件渲染（SwiftShader/llvmpipe）下降低像素比并关掉多重采样
function probeGPU() {
  try {
    const c = document.createElement('canvas');
    const gl = c.getContext('webgl2') || c.getContext('webgl');
    if (!gl) return '';
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    const name = String(dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER) || '');
    const lose = gl.getExtension('WEBGL_lose_context');
    if (lose) lose.loseContext();
    return name;
  } catch (_) {
    return '';
  }
}

async function boot() {
  const canvas = document.getElementById('gl');
  const labelRoot = document.getElementById('labels');
  const panelEl = document.getElementById('panel');

  const gpu = probeGPU();
  const soft = /swiftshader|llvmpipe|software|basic render/i.test(gpu);

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: !soft, powerPreference: 'high-performance' });
  } catch (e) {
    fail('无法初始化 WebGL，3D 地图不可用：' + (e && e.message ? e.message : e));
    return;
  }
  renderer.setPixelRatio(soft ? 0.8 : Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(0x081626, 1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  const bgCanvas = document.createElement('canvas');
  bgCanvas.width = 4;
  bgCanvas.height = 256;
  const bctx = bgCanvas.getContext('2d');
  const grd = bctx.createLinearGradient(0, 0, 0, 256);
  grd.addColorStop(0, '#102a44');
  grd.addColorStop(0.55, '#0a1a2a');
  grd.addColorStop(1, '#050c14');
  bctx.fillStyle = grd;
  bctx.fillRect(0, 0, 4, 256);
  const bgTex = new THREE.CanvasTexture(bgCanvas);
  bgTex.colorSpace = THREE.SRGBColorSpace;
  scene.background = bgTex;
  scene.fog = new THREE.FogExp2(0x081a26, 0.0021);
  const camera = new THREE.PerspectiveCamera(38, 1, 1, 900);

  scene.add(new THREE.HemisphereLight(0xdfefff, 0x1a2630, 1.5));
  const sun = new THREE.DirectionalLight(0xfff4e2, 1.6);
  sun.position.set(-70, 100, -60);
  scene.add(sun);

  // 纹理全部就绪后再开始渲染，避免地形先黑一下再冒出来
  const loader = new THREE.TextureLoader();
  const maxAniso = renderer.capabilities.getMaxAnisotropy();
  const load = (url, srgb) => new Promise((resolve) => loader.load(url, (tex) => {
    tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    tex.anisotropy = Math.min(8, maxAniso);
    resolve(tex);
  }, undefined, () => resolve(null)));
  const [terrainTex, normalTex, maskTex] = await Promise.all([
    load(DATA.assets.terrain, true), load(DATA.assets.normal, false), load(DATA.assets.mask, false)
  ]);
  if (!terrainTex || !normalTex || !maskTex) {
    fail('地形贴图加载失败，3D 地图不可用');
    return;
  }

  const world = buildWorld(scene, DATA, { terrainTex, normalTex, maskTex }, labelRoot, { quality: soft ? 'low' : 'high' });

  // ---------------- 相机与视图偏移 ----------------
  let W = 0, H = 0;
  let voX = 0, voY = 0, voGX = 0, voGY = 0, voAX = -1, voAY = -1;

  function applyViewOffset() {
    camera.setViewOffset(W, H, voX, voY, W, H);
    camera.updateProjectionMatrix();
    voAX = voX; voAY = voY;
  }

  function resizeIfNeeded() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    if (w === W && h === H) return;
    W = w; H = h;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    applyViewOffset();
    world.resize(w, h);
    world.measure();
    refitIfIdle();
  }

  function updateOffsetGoal() {
    const narrow = window.innerWidth <= 860;
    if (ui.panelOpen) {
      if (narrow) { voGX = 0; voGY = panelEl.offsetHeight / 2; }
      else { voGX = panelEl.offsetWidth / 2; voGY = 0; }
    } else { voGX = 0; voGY = 0; }
  }

  // ---------------- 导览状态 ----------------
  const tour = { on: false, paused: false, index: 0, phase: 'fly', t: 0, fly: 1.8, dwell: 6.2 };
  let userMoved = false;

  function syncTourUI() {
    ui.setTourState({ on: tour.on, paused: tour.paused, index: tour.index, total: ui.stops.length });
  }

  function focusStation(i) {
    const n = ui.stops.length;
    tour.index = ((i % n) + n) % n;
    const s = ui.stops[tour.index];
    const p = world.pinById(s.id);
    if (!p) return;
    world.setActive(s.id);
    ui.renderDetail(s);
    ui.setTab('detail');
    tour.t = 0;
    tour.phase = 'fly';
    syncTourUI();
    controls.setGoal({
      target: new THREE.Vector3(p.x, p.y0 + p.cfg.h * 0.6, p.z),
      dist: s.tier === 'S' ? 52 : s.tier === 'A' ? 46 : 42,
      phi: 1.02,
      theta: controls.cur.theta + 0.32
    });
  }

  function selectById(id) {
    const i = ui.indexOf(id);
    if (i < 0) return;
    if (tour.on && !tour.paused) tour.paused = true;
    focusStation(i);
  }

  function togglePlay() {
    if (!tour.on) {
      tour.on = true;
      tour.paused = false;
      focusStation(tour.index);
    } else if (tour.paused) {
      tour.paused = false;
      focusStation(tour.index);
    } else {
      tour.paused = true;
      syncTourUI();
    }
  }

  function step(d) {
    focusStation(tour.index + d);
  }

  function tickTour(dt) {
    if (!tour.on || tour.paused) return;
    const cap = Math.min(dt, 0.12); // 切回后台标签页时 dt 可能很大，按上限推进，避免一次跳过好几站
    tour.t += cap;
    if (tour.phase === 'fly') {
      if (tour.t >= tour.fly) { tour.phase = 'dwell'; tour.t = 0; }
      ui.setProgress(0);
    } else {
      // 缓慢环绕只作用于“剩余停留时间”，保证每站停留恰好 dwell 秒（低帧率下也不拖长）
      if (!reduceMotion()) controls.goal.theta += cap * 0.05;
      ui.setProgress(tour.t / tour.dwell);
      if (tour.t >= tour.dwell) {
        if (tour.index + 1 >= ui.stops.length) {
          tour.on = false; tour.paused = false; tour.phase = 'done'; syncTourUI(); ui.toast('全部站点导览完成');
        } else focusStation(tour.index + 1);
      }
    }
  }

  // ---------------- 相机控制 ----------------
  const controls = createControls(camera, canvas, {
    onUserInput() {
      userMoved = true;
      if (tour.on && !tour.paused) {
        tour.paused = true;
        syncTourUI();
        ui.toast('已暂停导览 · 点击「继续导览」恢复');
      }
    },
    onHover(cx, cy) {
      if (cx < 0) { setHover(null); return; }
      setHover(pickAt(cx, cy));
    },
    onClick(cx, cy) {
      const id = pickAt(cx, cy);
      if (id) selectById(id);
    }
  });

  let hoverId = null;

  // 拾取与用户看见的图钉一致：按针头、针柱的屏幕投影计算距离，并限制命中范围，
  // 空白处点击不会误选远处的站点。
  function pickAt(cx, cy) {
    const candidates = [];
    for (const pin of world.pins) {
      const head = pin.sh, base = pin.sb;
      if (!head?.ok || !base?.ok) continue;
      if (head.x < 0 || head.x > W || head.y < 0 || head.y > H || base.x < 0 || base.x > W || base.y < 0 || base.y > H) continue;
      const ax = head.x, ay = head.y, dx = base.x - ax, dy = base.y - ay;
      const length2 = dx * dx + dy * dy;
      const t = length2 ? Math.max(0, Math.min(1, ((cx - ax) * dx + (cy - ay) * dy) / length2)) : 0;
      const distance = Math.hypot(cx - (ax + t * dx), cy - (ay + t * dy));
      const headDist = Math.hypot(cx - ax, cy - ay);
      const lim = Math.max(18, Math.min(64, pin.headPx * 1.35));
      if (distance > lim && headDist > lim) continue;
      candidates.push({ id: pin.id, distance: Math.min(distance, headDist), head: headDist });
    }
    candidates.sort((a, b) => a.distance - b.distance || a.head - b.head);
    return candidates[0]?.id || null;
  }

  function setHover(id) {
    if (id === hoverId) return;
    hoverId = id;
    world.setHover(id);
    canvas.classList.toggle('pointing', !!id);
  }

  // ---------------- 自动取景：让全省落在“可视区域”里（扣掉侧栏、导览条） ----------------
  const fitCam = camera.clone();
  const fitPts = world.boundsPoints();
  function overviewGoal() {
    fitCam.copy(camera);
    const narrow = window.innerWidth <= 860;
    const availW = !narrow && ui.panelOpen ? W - panelEl.offsetWidth : W;
    const availH = narrow && ui.panelOpen ? H - panelEl.offsetHeight : H;
    const appTop = canvas.getBoundingClientRect().top;
    const brandBottom = (document.getElementById('brand').getBoundingClientRect().bottom - appTop);
    const safe = { x0: 18, x1: availW - 18, y0: narrow ? brandBottom + 12 : 18, y1: availH - 78 };
    const target = new THREE.Vector3(0, 2.0, 0);
    const sp = Math.sin(OVERVIEW.phi), cp = Math.cos(OVERVIEW.phi);
    const place = (dist) => fitCam.position.set(
      target.x + dist * sp * Math.sin(OVERVIEW.theta), target.y + dist * cp, target.z + dist * sp * Math.cos(OVERVIEW.theta)
    );
    const fits = (dist) => {
      place(dist);
      fitCam.lookAt(target);
      fitCam.updateMatrixWorld();
      fitCam.updateProjectionMatrix();
      for (const v of fitPts) {
        _v.copy(v).project(fitCam);
        const x = (_v.x * 0.5 + 0.5) * W, y = (-_v.y * 0.5 + 0.5) * H;
        if (_v.z < -1 || _v.z > 1 || x < safe.x0 || x > safe.x1 || y < safe.y0 || y > safe.y1) return false;
      }
      return true;
    };
    let lo = 24, hi = 340;
    for (let i = 0; i < 22; i++) {
      const mid = (lo + hi) / 2;
      if (fits(mid)) hi = mid; else lo = mid;
    }
    return { target, dist: hi, theta: OVERVIEW.theta, phi: OVERVIEW.phi };
  }

  function refitIfIdle() {
    if (userMoved || tour.on) return;
    controls.setGoal(overviewGoal());
  }

  const ui = createUI(DATA, DATA.order, {
    onPick: (id) => selectById(id),
    onStep: (d) => step(d),
    onTogglePlay: () => togglePlay(),
    onZoom: (dir) => controls.zoomBy(dir < 0 ? 0.78 : 1.28),
    onReset: () => { userMoved = false; tour.on = false; tour.paused = false; syncTourUI(); controls.setGoal(overviewGoal()); },
    onPanelToggle: () => { updateOffsetGoal(); refitIfIdle(); },
    onLayer: (name, on) => world.setLayer(name, on)
  });

  world.setActive(ui.stops[0].id);
  ui.renderDetail(ui.stops[0]);
  syncTourUI();

  window.addEventListener('resize', () => { resizeIfNeeded(); updateOffsetGoal(); });
  if (window.ResizeObserver) new ResizeObserver(() => resizeIfNeeded()).observe(canvas);

  // ---------------- 初始视角 ----------------
  resizeIfNeeded();
  updateOffsetGoal();
  voX = voGX; voY = voGY;
  applyViewOffset();
  controls.snapTo(overviewGoal());

  // ---------------- 渲染循环 ----------------
  let last = performance.now();
  let frames = 0;
  let fxTime = 0;
  let animOn = true;
  const motionQuery = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  const reduceMotion = () => !!(motionQuery && motionQuery.matches);
  if (reduceMotion()) {
    animOn = false;
    world.setAnim(false);
    document.getElementById('app').classList.add('frozen');
  }

  function frame(now) {
    const rawDt = Math.max(0, (now - last) / 1000);
    const dt = Math.min(0.25, rawDt);
    last = now;
    resizeIfNeeded();
    updateOffsetGoal();
    const kvo = 1 - Math.exp(-Math.min(rawDt, 0.25) * 12);
    voX += (voGX - voX) * kvo;
    voY += (voGY - voY) * kvo;
    if (Math.abs(voGX - voX) < 0.5) voX = voGX;
    if (Math.abs(voGY - voY) < 0.5) voY = voGY;
    if (voX !== voAX || voY !== voAY) applyViewOffset();
    controls.update(dt);
    tickTour(dt);
    if (animOn) fxTime += dt;
    world.update(dt, fxTime, camera, controls.cur.dist);
    scene.updateMatrixWorld(true);
    for (const m of world.hitMeshes) m.updateWorldMatrix(true, false);
    renderer.render(scene, camera);
    frames++;
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);

  // ---------------- 调试/验收接口 ----------------
  window.__jiangsuMap = {
    ready: true,
    gpu,
    quality: soft ? 'low' : 'high',
    unauthPhotos: ui.unconfirmed,
    licenseWarning: ui.licenseWarning,
    stops: ui.stops.map((s) => ({ id: s.id, name: s.name, tier: s.tier, lat: s.lat, lng: s.lng })),
    state() {
      return {
        activeId: world.activeId, hoverId: world.hoverId,
        tour: { on: tour.on, paused: tour.paused, index: tour.index, phase: tour.phase, t: tour.t },
        cam: controls.state(),
        panelOpen: ui.panelOpen, frames, W, H,
        dpr: renderer.getPixelRatio(), viewOffset: [voX, voY],
        settled: !animOn && controls.state().settled && voX === voGX && voY === voGY
      };
    },
    pin(id) {
      const p = world.pinById(id);
      if (!p) return null;
      const fx = world.fxState();
      return {
        id: p.id, name: p.name, tier: p.tier, x: p.x, z: p.z, ground: p.y0, height: p.cfg.h, radius: p.cfg.r,
        screen: p.sh.ok ? { x: p.sh.x, y: p.sh.y } : null,
        baseScreen: p.sb.ok ? { x: p.sb.x, y: p.sb.y } : null,
        headPx: p.headPx,
        glow: p.act, act: +p.act.toFixed(3),
        emissive: p.head.material.emissiveIntensity,
        haloOpacity: p.halo.material.opacity,
        haloScale: p.halo.scale.x,
        headScale: p.head.scale.x,
        ring: fx.ring, pulse: fx.pulse, beam: fx.beam && p.beam.visible,
        ringColor: '#' + p.color.getHexString(),
        labelShown: p.labelShown, labelOn: p.label.classList.contains('is-active'),
        labelRect: p.labelShown ? { x: p._lx, y: p._ly, w: p.lw, h: p.lh } : null,
        leader: p.leader.style.opacity !== '0'
      };
    },
    labels() {
      const rect = (el) => { const r = el.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height, text: el.textContent }; };
      return {
        pins: world.pins.filter((p) => p.labelShown).map((p) => ({ id: p.id, ...rect(p.label), leader: p.leader.style.opacity !== '0' })),
        places: world.places.filter((q) => q.shown).map((q) => ({ cls: q.cls, ...rect(q.el) }))
      };
    },
    project(lng, lat) { return project(lng, lat); },
    goto(i) { focusStation(i); },
    select(id) { selectById(id); },
    play() { togglePlay(); },
    setAnim(on) {
      animOn = !!on;
      world.setAnim(!!on);
      // 冻结时连标签的淡入淡出过渡一起关掉，静止画面应当立即完全静止
      document.getElementById('app').classList.toggle('frozen', !on);
    },
    setCamera(o) { controls.setGoal(o); controls.snap(); },
    photo() { return ui.photoState(); },
    setPanelOpen(v) { ui.setPanelOpen(!!v); },
    setLayer(name, on) { ui.setLayer(name, on); },
    reset() { ui.reset(); }
  };
}

const _v = new THREE.Vector3();

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();
