// 界面、详情、自动导览与交互
import * as THREE from 'three';
import { createMap, TIERS } from './map.js';
import { ATTRACTIONS, TOUR_ORDER } from './data/attractions.js';
import { PHOTOS } from './data/photos.js';

const $ = (s, r = document) => r.querySelector(s);
const app = $('#app');
const canvas = $('#gl');
const params = new URLSearchParams(location.search);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const hostOf = (u) => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return u; } };

const map = createMap(canvas, $('#labels'), ATTRACTIONS);
const byId = new Map(ATTRACTIONS.map((a) => [a.id, a]));
const tourOrder = TOUR_ORDER.filter((id) => byId.has(id));
const state = { selected: null, tier: 0, list: [], sidebarOpen: true, view: 'list' };
state.list = tourOrder.map((id) => byId.get(id));

// ---------- 相机飞行 ----------
let flight = null;
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
function flyRaw(to, dur = 2200) {
  const { camera, controls } = map;
  controls.autoRotate = false;
  controls.enabled = false;
  controls.enableDamping = false;
  if (controls._sphericalDelta) controls._sphericalDelta.set(0, 0, 0);
  if (controls._panOffset) controls._panOffset.set(0, 0, 0);
  if (controls._scale !== undefined) controls._scale = 1;
  controls.update(0);
  controls.enableDamping = true;
  const from = { target: controls.target.clone(), dist: camera.position.distanceTo(controls.target), pol: controls.getPolarAngle(), az: controls.getAzimuthalAngle() };
  let daz = to.az - from.az;
  while (daz > Math.PI) daz -= Math.PI * 2;
  while (daz < -Math.PI) daz += Math.PI * 2;
  flight = { from, to, daz, t0: performance.now(), dur: Math.max(1, dur) };
}
function flyTo(a, { dur = 2200, dist, pol, az } = {}) {
  const v = a.view || {};
  const d = dist ?? v.dist ?? 9;
  const s = Math.min(4.2, Math.max(0.42, d / 42));
  const pin = map.pinById(a.id);
  flyRaw({ target: new THREE.Vector3(a.x, pin.tier.height * 0.42 * s, a.z), dist: d, pol: pol ?? v.pol ?? 0.92, az: az ?? v.az ?? 0.42 }, dur);
}
function stepFlight(now) {
  if (!flight) return;
  // 导览相机接管期间暂停 OrbitControls，消化旧拖拽增量，避免飞站后目标被抢走
  map.controls.enabled = false;
  const k = flight.instant ? 1 : Math.min(1, (now - flight.t0) / flight.dur), e = ease(k);
  const { from, to } = flight;
  const t = map.controls.target;
  t.lerpVectors(from.target, to.target, e);
  const dist = THREE.MathUtils.clamp(Math.exp(Math.log(from.dist) + (Math.log(to.dist) - Math.log(from.dist)) * e), 2.2, 330);
  const pol = THREE.MathUtils.clamp(from.pol + (to.pol - from.pol) * e, 0.12, 1.34), az = from.az + flight.daz * e;
  map.camera.position.set(t.x + dist * Math.sin(pol) * Math.sin(az), t.y + dist * Math.cos(pol), t.z + dist * Math.sin(pol) * Math.cos(az));
  map.camera.lookAt(t);
  if (k >= 1) {
    flight = null;
    map.controls.enabled = true;
    map.controls.update(0); // 清除动画期间累积的滚轮/拖拽增量，后续手动操作不受影响
  }
}
const OVERVIEW = { target: new THREE.Vector3(0.5, 0, 1.5), dist: 132, pol: 0.74, az: -0.06 };
function zoomBy(f) {
  const { camera, controls } = map;
  flyRaw({ target: controls.target.clone(), dist: THREE.MathUtils.clamp(camera.position.distanceTo(controls.target) * f, controls.minDistance, controls.maxDistance), pol: controls.getPolarAngle(), az: controls.getAzimuthalAngle() }, 380);
}

// ---------- 侧栏渲染 ----------
const listEl = $('#list-view'), detailEl = $('#detail-view');
function photoOf(a) { return PHOTOS[a.id] || null; }
function creditHtml(a, short) {
  const p = photoOf(a);
  if (!p) return '';
  const author = p.author || '未署名';
  const lic = p.licenseUrl ? '<a href="' + esc(p.licenseUrl) + '" target="_blank" rel="noopener">' + esc(p.license) + '</a>' : esc(p.license || '');
  return (short ? '照片：' : '照片：') + '<a href="' + esc(p.page) + '" target="_blank" rel="noopener">' + esc(author) + '</a> · ' + lic + ' · <a href="' + esc(p.page) + '" target="_blank" rel="noopener">Wikimedia Commons</a>';
}
function renderList() {
  $('#sb-count').textContent = state.list.length + ' 处';
  $('#brand-sub').textContent = ATTRACTIONS.length + ' 处景点 · 三级图钉 · 自动导览';
  listEl.innerHTML = state.list.map((a) => {
    const p = photoOf(a), t = TIERS[a.tier];
    return '<button class="card" data-id="' + a.id + '">' +
      (p ? '<img loading="lazy" decoding="async" src="' + p.thumb + '" alt="">' : '<img alt="">') +
      '<div class="c-main"><div class="c-top"><span class="c-name">' + esc(a.name) + '</span><span class="badge t' + a.tier + '">' + t.name + '</span></div>' +
      '<div class="c-sub">' + esc(a.district) + (a.duration ? ' · ' + esc(a.duration) : '') + '</div>' +
      '<div class="c-sum">' + esc(a.summary) + '</div></div></button>';
  }).join('');
  markActiveCard();
}
function markActiveCard() {
  for (const c of listEl.querySelectorAll('.card')) c.classList.toggle('active', c.dataset.id === state.selected);
}
function showView(v) {
  state.view = v;
  listEl.hidden = v !== 'list';
  detailEl.hidden = v !== 'detail';
}
function renderDetail(a) {
  const p = photoOf(a), t = TIERS[a.tier];
  const grid = [['门票', a.ticket], ['开放时间', a.hours], ['建议时长', a.duration], ['最佳时段', a.best_time], ['交通', a.metro, true], ['预约', a.booking, true]]
    .filter((x) => x[1])
    .map((x) => '<div' + (x[2] ? ' class="wide"' : '') + '><b>' + x[0] + '</b><span>' + esc(x[1]) + '</span></div>').join('');
  const li = (arr) => (arr || []).map((s) => '<li>' + esc(s) + '</li>').join('');
  const src = (a.sources || []).slice(0, 3).map((u) => '<a href="' + esc(u) + '" target="_blank" rel="noopener">' + esc(hostOf(u)) + '</a>').join(' · ');
  detailEl.innerHTML =
    '<div class="dt-photo">' + (p ? '<img decoding="async" src="' + p.src + '" alt="' + esc(a.name) + '实景照片">' : '') + '<div class="dt-credit">' + creditHtml(a) + '</div></div>' +
    '<div class="dt-body"><div class="dt-bar"><button class="dt-back" id="dt-back">‹ 返回列表</button><span class="badge t' + a.tier + '">' + t.name + '</span></div>' +
    '<h2 class="dt-title">' + esc(a.name) + '<small>' + esc(a.name_en) + '</small></h2>' +
    '<div class="dt-meta">' + esc(a.district) + ' · ' + a.lat.toFixed(4) + '°N ' + a.lng.toFixed(4) + '°E</div>' +
    '<p class="dt-sum">' + esc(a.summary) + '</p>' +
    '<div class="dt-grid">' + grid + '</div>' +
    '<h3 class="dt-h">主要看点</h3><ul class="dt-list">' + li(a.highlights) + '</ul>' +
    '<h3 class="dt-h">游玩贴士</h3><ul class="dt-list tips">' + li(a.tips) + '</ul></div>' +
    '<div class="dt-nav"><button id="dt-prev">‹ 上一站</button><button id="dt-next">下一站 ›</button></div>' +
    '<div class="dt-note">实用信息据公开资料整理（' + esc(a.info_date || '2026-12') + '），票价与开放时间可能调整，出行前请以官方公告为准。' + (src ? '<br>信息参考：' + src : '') + '</div>';
  detailEl.scrollTop = 0;
  $('#dt-back').onclick = () => showView('list');
  $('#dt-prev').onclick = () => step(-1);
  $('#dt-next').onclick = () => step(1);
}
function renderTourCard(a) {
  const card = $('#tourcard');
  if (!a || state.sidebarOpen) { card.classList.remove('show'); card.innerHTML = ''; return; }
  const p = photoOf(a), t = TIERS[a.tier];
  const idx = state.list.findIndex((x) => x.id === a.id);
  card.innerHTML = '<div class="tc-body">' + (p ? '<img decoding="async" src="' + p.thumb + '" alt="">' : '') +
    '<div style="min-width:0"><div class="tc-meta" style="--c:' + t.css + '">' + (idx >= 0 ? '第 ' + (idx + 1) + ' 站 · ' : '') + '<b>' + t.name + '</b> · ' + esc(a.district) + '</div>' +
    '<p class="tc-name">' + esc(a.name) + '</p><p class="tc-sum">' + esc(a.summary) + '</p></div></div>' +
    '<div class="tc-foot"><span>' + creditHtml(a, true) + '</span><button id="tc-open">展开详情</button></div>';
  card.classList.add('show');
  $('#tc-open').onclick = () => { setSidebar(true); showView('detail'); };
}

// ---------- 选中 ----------
function select(id, { fly = true, dur = 2200, fromTour = false } = {}) {
  const a = byId.get(id);
  if (!a) return;
  state.selected = id;
  map.setActive(id);
  if (fly) flyTo(a, { dur });
  renderDetail(a);
  showView('detail');
  renderTourCard(a);
  app.classList.add('has-active');
  markActiveCard();
  if (!fromTour) {
    const idx = state.list.findIndex((x) => x.id === id);
    if (idx >= 0) { tour.i = idx; tour.phase = flight ? 'fly' : 'idle'; tour.t0 = performance.now(); }
    updateTourUI();
  }
}
function step(d) {
  const L = state.list;
  if (!L.length) return;
  const cur = L.findIndex((x) => x.id === state.selected);
  const next = cur < 0 ? (d > 0 ? 0 : L.length - 1) : (cur + d + L.length) % L.length;
  tourGoto(next);
}

// ---------- 自动导览 ----------
const tour = { playing: false, i: -1, phase: 'idle', t0: 0, dwell: 7200, fly: 2600 };
function tourGoto(i) {
  const L = state.list;
  if (!L.length) return;
  tour.i = ((i % L.length) + L.length) % L.length;
  // 结束上一站播放状态，若有长跳先刷掉旧镜头等待
  stepFlight(performance.now() + 50);
  select(L[tour.i].id, { dur: tour.fly, fromTour: true });
  tour.phase = 'fly';
  tour.t0 = performance.now();
  updateTourUI();
}
function tourPlay() {
  const L = state.list;
  if (!L.length) return;
  tour.playing = true;
  if (tour.i < 0 || tour.phase === 'done' || tour.phase === 'idle') tourGoto(tour.i < 0 ? 0 : tour.i);
  else { select(L[tour.i].id, { dur: tour.fly, fromTour: true }); tour.phase = 'fly'; tour.t0 = performance.now(); }
  updateTourUI();
}
function tourPause() {
  tour.playing = false;
  map.controls.autoRotate = false;
  updateTourUI();
}
function stepTour(now) {
  const L = state.list;
  if (!tour.playing) return;
  if (tour.phase === 'fly') {
    if (!flight) { tour.phase = 'dwell'; tour.t0 = now; map.controls.autoRotate = true; }
    $('#tour-fill').style.transform = 'scaleX(0)';
  } else if (tour.phase === 'dwell') {
    const k = Math.min(1, (now - tour.t0) / tour.dwell);
    $('#tour-fill').style.transform = 'scaleX(' + k.toFixed(3) + ')';
    if (k >= 1) {
      map.controls.autoRotate = false;
      if (tour.i >= L.length - 1) { tour.playing = false; tour.phase = 'done'; updateTourUI(); }
      else tourGoto(tour.i + 1);
    }
  }
}
function updateTourUI() {
  const L = state.list;
  const btn = $('#btn-play');
  btn.classList.toggle('playing', tour.playing);
  btn.textContent = tour.playing ? '⏸ 暂停导览' : (tour.phase === 'done' ? '↻ 重新导览' : '▶ 自动导览');
  const cur = tour.i >= 0 && L[tour.i] ? L[tour.i] : null;
  $('#tour-count').textContent = (cur ? tour.i + 1 : 0) + ' / ' + L.length;
  $('#tour-name').textContent = cur ? cur.name : '';
  if (!tour.playing) $('#tour-fill').style.transform = 'scaleX(' + (tour.phase === 'done' ? 1 : 0) + ')';
}

// ---------- 侧栏 ----------
function setSidebar(open) {
  state.sidebarOpen = open;
  app.classList.toggle('sb-closed', !open);
  app.classList.toggle('sb-open', open);
  // 清空 flex 布局计算前的旧宽度，让地图在侧栏动画中同步重排
  const wrap = $('#map-wrap');
  wrap.style.minWidth = '0';
  wrap.style.maxWidth = '100%';
  $('#sb-toggle').textContent = open ? '›' : '‹';
  $('#sb-toggle').setAttribute('aria-expanded', String(open));
  renderTourCard(state.selected ? byId.get(state.selected) : null);
}
function setTier(n) {
  state.tier = n;
  state.list = tourOrder.map((id) => byId.get(id)).filter((a) => !n || a.tier === n);
  for (const b of document.querySelectorAll('.tier-chip')) b.classList.toggle('on', Number(b.dataset.tier) === n);
  tour.i = -1; tour.phase = 'idle'; tour.playing = false; map.controls.autoRotate = false;
  if (state.selected && !state.list.some((a) => a.id === state.selected)) {
    state.selected = null; map.setActive(null); app.classList.remove('has-active'); renderTourCard(null);
  }
  showView('list');
  renderList();
  if (state.selected) renderTourCard(byId.get(state.selected));
  updateTourUI();
}

// ---------- 事件 ----------
let down = null;
canvas.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; canvas.classList.add('dragging'); });
window.addEventListener('pointerup', (e) => {
  canvas.classList.remove('dragging');
  if (!down) return;
  const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y), dt = performance.now() - down.t;
  const was = down; down = null;
  if (moved > 6 || dt > 600 || e.target !== canvas) return;
  const id = map.pick(e.clientX, e.clientY);
  if (id) select(id, { dur: 1500 });
});
let hoverPending = null;
canvas.addEventListener('pointermove', (e) => { hoverPending = { x: e.clientX, y: e.clientY }; });
canvas.addEventListener('pointerleave', () => { hoverPending = null; map.setHover(null); canvas.classList.remove('hot'); });
map.controls.addEventListener('start', () => { flight = null; map.controls.enabled = true; if (tour.playing) tourPause(); });
for (const p of map.pins) {
  p.el.addEventListener('click', () => select(p.id, { dur: 1500 }));
  p.el.addEventListener('pointerenter', () => map.setHover(p.id));
  p.el.addEventListener('pointerleave', () => map.setHover(null));
}
listEl.addEventListener('click', (e) => {
  const c = e.target.closest('.card');
  if (c) select(c.dataset.id, { dur: 1800 });
});
$('#tier-filter').addEventListener('click', (e) => { const b = e.target.closest('.tier-chip'); if (b) setTier(Number(b.dataset.tier)); });
$('#sb-toggle').addEventListener('click', () => setSidebar(!state.sidebarOpen));
$('#btn-play').addEventListener('click', () => (tour.playing ? tourPause() : tourPlay()));
$('#btn-prev').addEventListener('click', () => step(-1));
$('#btn-next').addEventListener('click', () => step(1));
$('#btn-zoom-in').addEventListener('click', () => zoomBy(0.68));
$('#btn-zoom-out').addEventListener('click', () => zoomBy(1.45));
$('#btn-reset').addEventListener('click', () => { if (tour.playing) tourPause(); flyRaw(OVERVIEW, 1600); });
$('#compass').addEventListener('click', () => { const c = map.controls; flyRaw({ target: c.target.clone(), dist: map.camera.position.distanceTo(c.target), pol: c.getPolarAngle(), az: 0 }, 900); });
for (const b of document.querySelectorAll('.chip')) {
  b.addEventListener('click', () => { const on = !b.classList.contains('on'); b.classList.toggle('on', on); map.setLayer(b.dataset.layer, on); });
}
window.addEventListener('keydown', (e) => {
  if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
  if (e.key === 'ArrowRight') { step(1); e.preventDefault(); }
  else if (e.key === 'ArrowLeft') { step(-1); e.preventDefault(); }
  else if (e.key === ' ') { tour.playing ? tourPause() : tourPlay(); e.preventDefault(); }
  else if (e.key === 'Escape') { showView('list'); }
});
const ro = new ResizeObserver(() => { const r = $('#map-wrap').getBoundingClientRect(); map.resize(r.width, r.height); });
ro.observe($('#map-wrap'));
document.addEventListener('hud-layout', () => map.measure());

// ---------- 启动 ----------
renderList();
updateTourUI();
const r0 = $('#map-wrap').getBoundingClientRect();
map.resize(r0.width, r0.height);
map.measure();
if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => map.measure());
if (params.has('embed') || params.get('sidebar') === '0') setSidebar(false);
const startIdx = params.has('i') ? Number(params.get('i')) : params.has('stop') ? tourOrder.indexOf(params.get('stop')) : -1;
if (startIdx >= 0 && state.list[startIdx]) {
  const a = state.list[startIdx];
  select(a.id, { dur: 1, fromTour: true });
  tour.i = startIdx; tour.phase = 'idle';
  stepFlight(performance.now() + 10);
  updateTourUI();
}
if (params.has('play')) setTimeout(tourPlay, 600);

const compassEl = $('#compass span');
let last = performance.now(), frames = 0;
function frame(now) {
  // 上限 0.25s：低帧率（软件渲染）时动画按真实时间推进，而不是慢动作
  const dt = Math.min(0.25, Math.max(0.001, (now - last) / 1000));
  last = now;
  if (hoverPending) {
    const id = map.pick(hoverPending.x, hoverPending.y);
    map.setHover(id);
    canvas.classList.toggle('hot', !!id);
    hoverPending = null;
  }
  stepFlight(now);
  stepTour(now);
  map.update(dt, now / 1000);
  compassEl.style.transform = 'rotate(' + map.controls.getAzimuthalAngle().toFixed(3) + 'rad)';
  if (++frames === 2) { $('#loading').classList.add('done'); map.measure(); }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

window.__guide = {
  map, state, tour, select, play: tourPlay, pause: tourPause, goto: tourGoto, setSidebar, setTier, flyRaw, OVERVIEW,
  info() {
    return { selected: state.selected, playing: tour.playing, i: tour.i, phase: tour.phase, sidebar: state.sidebarOpen, view: state.view, tier: state.tier, list: state.list.map((a) => a.id), pins: map.debug(), flight: !!flight, camera: { dist: +map.camera.position.distanceTo(map.controls.target).toFixed(2), az: +map.controls.getAzimuthalAngle().toFixed(3), pol: +map.controls.getPolarAngle().toFixed(3), target: map.controls.target.toArray().map((v) => +v.toFixed(2)) } };
  }
};
