// 广东入口：读取内联数据包，装配 3D 场景、导览与界面
import { World } from './scene.js';
import { Tour } from './tour.js';
import { UI } from './ui.js';

function readData() {
  const el = document.getElementById('app-data');
  if (!el) throw new Error('缺少内联数据包 #app-data');
  return JSON.parse(el.textContent);
}

async function boot() {
  const DATA = readData();
  const params = new URLSearchParams(location.search);
  const ui = new UI({ data: DATA });
  let world;
  try {
    world = new World({
      quality: params.get('q') || undefined,
      stage: document.getElementById('stage'),
      canvas: document.getElementById('gl'),
      labels: document.getElementById('labels'),
      data: DATA,
      onPick: (id) => { ui.setTab('detail'); tour.goto(DATA.stops.findIndex((s) => s.id === id)); },
    });
    await world.init();
  } catch (err) {
    console.error(err);
    ui.showError('无法初始化 3D 渲染（需要浏览器支持 WebGL）。错误：' + (err && err.message ? err.message : err));
    return;
  }

  const tour = new Tour({
    stops: DATA.stops,
    world,
    dwell: 5.0,
    flyDur: 1.5,
    onChange: (ev) => {
      if (ev.type === 'stop') { ui.renderDetail(ev.stop); ui.setTab('detail'); }
      else if (ev.type === 'end') ui.toast('导览结束 · 已到达最后一站');
      else if (ev.type === 'pause' && ev.reason === 'user') ui.toast('已暂停导览，可自由浏览地图');
      ui.updateHud(tour);
    },
  });

  world.onUserInput = () => tour.interrupt();

  ui.cb = {
    onPlayToggle: () => tour.toggle(),
    onPrev: () => tour.prev(),
    onNext: () => tour.next(),
    onSelect: (id) => { ui.setTab('detail'); tour.goto(DATA.stops.findIndex((s) => s.id === id)); },
    onLocate: (id) => { const v = world.focusView(id); if (v) { tour.interrupt(); world.controls.flyTo(v, 1.4); } },
    // 导览飞行途中 tween 会每帧覆写 goal，不先取消的话缩放按钮等于没点
    onZoom: (dir) => { tour.interrupt(); const c = world.controls; c.tween = null; c.goal.dist = Math.min(c.limits.maxDist, Math.max(c.limits.minDist, c.goal.dist * (dir > 0 ? 1.3 : 1 / 1.3))); },
    onReset: () => { tour.interrupt(); world.overview(false); },
  };

  if (window.innerWidth < 640) ui.setSidebar(false, true);
  if (params.get('sidebar') === '0') ui.setSidebar(false, true);

  let last = performance.now();
  const stats = { frames: 0, maxDt: 0, sumDt: 0 };
  function frame(now) {
    const dt = Math.min(0.25, Math.max(0, (now - last) / 1000));
    last = now;
    stats.frames++; stats.sumDt += dt; if (dt > stats.maxDt) stats.maxDt = dt;
    tour.update(dt);
    world.update(dt);
    ui.updateHud(tour);
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);

  const stopParam = parseInt(params.get('stop') || '0', 10);
  if (stopParam >= 1 && stopParam <= DATA.stops.length) tour.goto(stopParam - 1, { fly: false });
  if (params.get('autoplay') === '1') tour.play();

  // 核验与调试接口（验收脚本只通过真实鼠标 / 触控 / 按钮交互选站，本接口仅用于读状态与测量）
  window.__guide = {
    ready: true,
    stops: () => DATA.stops.map((s, i) => ({ index: i, id: s.id, name: s.name, tier: s.tier, city: s.city, district: s.district, lon: s.lon, lat: s.lat, objectKind: s.objectKind })),
    state: () => ({
      index: tour.index, playing: tour.playing, phase: tour.phase, progress: tour.progress,
      sidebarOpen: ui.sidebarOpen, tab: ui.tab, activeId: world.activeId || null,
      frames: stats.frames, maxDt: stats.maxDt, avgDt: stats.sumDt / Math.max(1, stats.frames), frame: world.frame,
    }),
    camera: () => ({ ...world.controls.cur, animating: world.controls.animating }),
    pin: (id) => world.pinDebug(id),
    pins: () => world.pins.map((p) => world.pinDebug(p.id)),
    layout: () => ({ placed: world._lastPlaced, pins: world.pins.map((p) => ({ id: p.id, ...p.dbg, leader: p.leader.getAttribute('d') })) }),
    goto: (i, fly = true) => tour.goto(i, { fly }),
    play: () => tour.play(),
    pause: () => tour.pause(),
    next: () => tour.next(),
    prev: () => tour.prev(),
    setSidebar: (open) => ui.setSidebar(open),
    freeze: (on) => { world.frozen = !!on; },
    overview: () => world.overview(false),
    toastText: () => { const t = document.getElementById('toast'); return t ? { text: t.textContent, on: t.classList.contains('is-on') } : null; },
    world,
    stats: () => world.stats,
    size: () => ({
      w: world.width, h: world.height, cw: world.canvas.width, ch: world.canvas.height,
      quality: world.quality, gpu: world.gpuName, segX: world.segX, ...world.stats,
    }),
  };
  ui.updateHud(tour);
  ui.hideLoading();
}

boot();
