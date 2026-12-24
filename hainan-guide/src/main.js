// 入口：装配场景、导览状态机、渲染循环
import * as THREE from 'three';
import { buildWorld } from './world.js';
import { createControls } from './controls.js';
import { createUI } from './ui.js';
import { project } from './geo.js';

const DATA = window.__HAINAN_DATA__;
const OVERVIEW = { theta: -0.3, phi: 0.88 }; // 总览视角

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
  renderer.setPixelRatio(soft ? 0.8 : Math.min(window.devicePixelRatio || 1, 2)); // 软件渲染是填充率瓶颈，内部降分辨率换帧数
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
  scene.fog = new THREE.FogExp2(0x0a1a2a, 0.0021);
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
  const tour = { on: false, paused: false, index: 0, phase: 'fly', t: 0, fly: 1.8, dwell: 6.5 };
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
      dist: s.tier === 'S' ? 50 : s.tier === 'A' ? 44 : 40,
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
  const pickRay = new THREE.Raycaster();
  const pickMouse = new THREE.Vector2();
  const pickWorld = new THREE.Vector3();

  function pickAt(cx, cy) {
    const bounds = canvas.getBoundingClientRect();
    if (cx < bounds.left || cx > bounds.right || cy < bounds.top || cy > bounds.bottom) return null;
    pickMouse.set((cx - bounds.left) / bounds.width * 2 - 1, -(cy - bounds.top) / bounds.height * 2 + 1);
    camera.updateMatrixWorld(true);
    scene.updateMatrixWorld(true);
    for (const mesh of world.hitMeshes) mesh.updateWorldMatrix(true, false);
    pickRay.setFromCamera(pickMouse, camera);
    const nearest = pickRay.intersectObjects(world.hitMeshes, false).find(hit => hit.distance > Math.SQRT2 * Math.max(1, camera.near));
    const candidates = [];
    const focalPx = H / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
    for (const pin of world.pins) {
      const head = pin.sh, base = pin.sb;
      if (!head?.ok || !base?.ok) continue;
      pickWorld.copy(pin.headWorld).applyMatrix4(camera.matrixWorldInverse);
      if (pickWorld.z >= -camera.near) continue;
      const depth = -pickWorld.z;
      const headUnits = pin.cfg.r;
      const radiusPx = Math.min(20, Math.max(5, focalPx * headUnits / depth));
      const ax = head.x, dx = base.x - ax, ay = head.y, dy = base.y - ay;
      const l2 = dx * dx + dy * dy;
      const t = l2 ? Math.max(0, Math.min(1, ((cx - ax) * dx + (cy - ay) * dy) / l2)) : 0;
      const x = ax + t * dx, y = ay + t * dy;
      const distance = Math.hypot(cx - x, cy - y);
      if (distance <= radiusPx) candidates.push({ id: pin.id, distance, depth, head: Math.hypot(cx - ax, cy - ay) });
    }
    // 重叠针柱消歧：当前针确实在命中范围内时不因亚像素差跳到邻针；离开后才按真实深度选择。
    if (candidates.some(candidate => candidate.id === world.activeId)) return world.activeId;
    if (nearest) return nearest.object.userData.id || null;
    candidates.sort((a, b) => distance - b.distance || a.depth - b.depth || a.head - b.head);
    return candidates[0]?.id || null;
  }

  function setHover(id) {
    if (id === hoverId) return;
    hoverId = id;
    world.setHover(id);
    canvas.classList.toggle('pointing', !!id);
  }

  // ---------------- 自动取景：让全省落在“可视区域”里（扣掉侧栏、导览条） ----------------
  // 对相机距离做二分：所有包围盒角点与图钉顶点的屏幕投影都进入安全框的最小距离
  const fitCam = camera.clone();
  const fitPts = world.boundsPoints();
  function overviewGoal() {
    fitCam.copy(camera); // 带上当前的宽高比与视图偏移，投影才和真实画面一致
    const narrow = window.innerWidth <= 860;
    const availW = !narrow && ui.panelOpen ? W - panelEl.offsetWidth : W;
    const availH = narrow && ui.panelOpen ? H - panelEl.offsetHeight : H;
    // 窄屏时标题和图例占掉顶部一整条，取景要避开它；宽屏时它们只占左上角，不挡居中的地图
    const appTop = canvas.getBoundingClientRect().top;
    const brandBottom = (document.getElementById('brand').getBoundingClientRect().bottom - appTop);
    const safe = { x0: 18, x1: availW - 18, y0: narrow ? brandBottom + 12 : 18, y1: availH - 78 };
    const target = new THREE.Vector3(0, 2.2, 0.5);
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
    let lo = 30, hi = 320;
    for (let i = 0; i < 20; i++) {
      const mid = (lo + hi) / 2;
      if (fits(mid)) hi = mid; else lo = mid;
    }
    return { target, dist: hi, theta: OVERVIEW.theta, phi: OVERVIEW.phi };
  }

  function refitIfIdle() {
    // 用户没动过相机、也没在导览时，视口变化（改窗口、收起侧栏）就重新取景
    if (userMoved || tour.on) return;
    const g = overviewGoal();
    controls.setGoal(g);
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
  // 系统开启“减少动态效果”时：不播动画和导览环绕（用户仍可手动开关动画）
  const motionQuery = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  const reduceMotion = () => !!(motionQuery && motionQuery.matches);
  if (reduceMotion()) {
    animOn = false;
    world.setAnim(false);
    document.getElementById('app').classList.add('frozen');
  }

  function frame(now) {
    const rawDt = Math.max(0, (now - last) / 1000);
    // 动画按真实时间推进：低帧率（软件渲染、后台标签页）下不能变成慢动作，只在切换标签页回来时截断大跳变
    const dt = Math.min(0.25, rawDt);
    last = now;
    resizeIfNeeded();
    updateOffsetGoal();
    // 视图偏移按真实时间缓动（不按帧），低帧率下也能在固定时长内收敛；接近目标时精确吸附，
    // 否则指数逼近永远差一点点，会让静止画面持续微移（表现为整幅画面缓慢漂移）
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
  window.__hainanMap = {
    ready: true,
    gpu,
    quality: soft ? 'low' : 'high',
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
        id: p.id, tier: p.tier, x: p.x, z: p.z, ground: p.y0, height: p.cfg.h, radius: p.cfg.r,
        screen: p.sh.ok ? { x: p.sh.x, y: p.sh.y } : null,
        baseScreen: p.sb.ok ? { x: p.sb.x, y: p.sb.y } : null,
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
    setCamera(o) {
      const g = Object.assign({}, o || {});
      if (Array.isArray(g.target)) g.target = new THREE.Vector3(Number(g.target[0]), Number(g.target[1]), Number(g.target[2]));
      controls.setGoal(g); controls.snap();
      return controls.state();
    },
    photo() { return ui.photoState(); },
    pickAt(cx, cy) { return pickAt(cx, cy); },
    freeze(on) { this.setAnim(!on); return !on; },
    licenseInfo() {
      const unconfirmedLicenses = ui.stops.filter((s) => s.photo && (s.photo.usageConfirmed === false || s.photo.licenseUnconfirmed === true)).map((s) => s.id);
      const g = document.getElementById('license-global');
      const gr = g ? g.getBoundingClientRect() : null;
      return {
        unconfirmedLicenses,
        policy: DATA.licensePolicy || '',
        checkedCount: ui.stops.filter((s) => s.photo && s.photo.checked === true).length,
        globalVisible: !!(gr && gr.width > 0 && gr.height > 0),
        globalText: g ? g.textContent : ''
      };
    },
    photos() {
      return ui.stops.map((s) => ({ id: s.id, file: s.photo && s.photo.file, author: s.photo && s.photo.author, license: s.photo && s.photo.license, licenseUrl: s.photo && s.photo.licenseUrl, sourcePage: s.photo && s.photo.sourcePage, usageConfirmed: s.photo && s.photo.usageConfirmed, checked: s.photo && s.photo.checked, licenseWarning: s.photo && s.photo.licenseWarning, checkedScope: s.photo && s.photo.checkedScope, visualEvidence: s.photo && s.photo.visualEvidence }));
    },
    setPanelOpen(v) { ui.setPanelOpen(!!v); },
    setLayer(name, on) { ui.setLayer(name, on); },
    reset() { ui.reset(); }
  };
}

const _v = new THREE.Vector3();

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
else boot();
