// 地图相机控制：左键拖动平移（抓住地面）、滚轮/双指缩放（朝光标）、右键拖动旋转、键盘操作
import * as THREE from 'three';
import { WORLD, clamp, easeInOut } from './config.js';

export class MapControls {
  constructor(camera, dom, { onUserInput } = {}) {
    this.camera = camera;
    this.dom = dom;
    this.onUserInput = onUserInput || (() => {});
    this.cur = { tx: 0, ty: 0, tz: 0, theta: 0, phi: 0.75, dist: 90 };
    this.goal = { ...this.cur };
    // 广东经度跨度约 7.95°，竖屏（390px）全景需要更远的机位
    this.limits = { minDist: 6, maxDist: 330, minPhi: 0.16, maxPhi: 1.36 };
    this.tween = null;
    this.pointers = new Map();
    this.dragging = false;
    this._ray = new THREE.Raycaster();
    this._plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
    this._v = new THREE.Vector3();
    this._ndc = new THREE.Vector2();
    this._bind();
  }

  // ---------- 地面拾取 ----------
  groundAt(clientX, clientY, planeY, out) {
    const r = this.dom.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    this._ndc.set(((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
    this._ray.setFromCamera(this._ndc, this.camera);
    this._plane.constant = -planeY;
    const hit = this._ray.ray.intersectPlane(this._plane, out);
    if (!hit) return null;
    // 射线接近水平时限制距离，避免平移飞出地图
    out.x = clamp(out.x, -WORLD.w, WORLD.w);
    out.z = clamp(out.z, -WORLD.h, WORLD.h);
    return out;
  }

  // ---------- 事件 ----------
  _bind() {
    const d = this.dom;
    d.addEventListener('contextmenu', (e) => e.preventDefault());
    d.addEventListener('pointerdown', (e) => this._down(e));
    d.addEventListener('pointermove', (e) => this._move(e));
    d.addEventListener('pointerup', (e) => this._up(e));
    d.addEventListener('pointercancel', (e) => this._up(e));
    d.addEventListener('wheel', (e) => this._wheel(e), { passive: false });
    window.addEventListener('keydown', (e) => this._key(e));
  }

  _cancelTween() {
    if (this.tween) this.tween = null;
  }

  _down(e) {
    if (e.target !== this.dom) return;
    try { this.dom.setPointerCapture(e.pointerId); } catch (_) { /* ignore */ }
    this.pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    this._cancelTween();
    this.dragging = true;
    this.mode = e.pointerType === 'mouse' ? (e.button === 2 || e.button === 1 || e.shiftKey ? 'rotate' : 'pan') : 'pan';
    if (this.pointers.size === 2) {
      const [a, b] = [...this.pointers.values()];
      this.pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), ang: Math.atan2(b.y - a.y, b.x - a.x), cx: (a.x + b.x) / 2, cy: (a.y + b.y) / 2 };
      this.mode = 'pinch';
    } else if (this.mode === 'pan') {
      this.grab = this.groundAt(e.clientX, e.clientY, this.cur.ty, new THREE.Vector3());
    }
    this.onUserInput('drag-start', e);
  }

  _move(e) {
    const p = this.pointers.get(e.pointerId);
    if (!p) return;
    const dx = e.clientX - p.x, dy = e.clientY - p.y;
    p.x = e.clientX; p.y = e.clientY;
    if (this.mode === 'pan' && this.pointers.size === 1) {
      const now = this.groundAt(e.clientX, e.clientY, this.cur.ty, this._v);
      if (now && this.grab) {
        const gx = this.grab.x - now.x, gz = this.grab.z - now.z;
        for (const s of [this.cur, this.goal]) { s.tx += gx; s.tz += gz; }
        this._clampTarget(this.cur); this._clampTarget(this.goal);
        this.apply();
        // 以新相机重新求抓取点，保证“抓住地面”的手感
        this.grab = this.groundAt(e.clientX, e.clientY, this.cur.ty, new THREE.Vector3());
      }
    } else if (this.mode === 'rotate') {
      this.goal.theta -= dx * 0.0055;
      this.goal.phi = clamp(this.goal.phi - dy * 0.0045, this.limits.minPhi, this.limits.maxPhi);
    } else if (this.mode === 'pinch' && this.pointers.size === 2) {
      const [a, b] = [...this.pointers.values()];
      const dist = Math.hypot(a.x - b.x, a.y - b.y);
      const ang = Math.atan2(b.y - a.y, b.x - a.x);
      if (this.pinch.d > 0) {
        this.goal.dist = clamp(this.goal.dist * (this.pinch.d / Math.max(dist, 1)), this.limits.minDist, this.limits.maxDist);
        let da = ang - this.pinch.ang;
        if (da > Math.PI) da -= Math.PI * 2;
        if (da < -Math.PI) da += Math.PI * 2;
        this.goal.theta += da;
      }
      this.pinch = { d: dist, ang, cx: (a.x + b.x) / 2, cy: (a.y + b.y) / 2 };
    }
  }

  _up(e) {
    if (!this.pointers.has(e.pointerId)) return;
    this.pointers.delete(e.pointerId);
    try { this.dom.releasePointerCapture(e.pointerId); } catch (_) { /* ignore */ }
    if (this.pointers.size === 0) {
      this.dragging = false;
      this.mode = null;
      this.grab = null;
      this.pinch = null;
    } else if (this.pointers.size === 1) {
      const [rest] = [...this.pointers.values()];
      this.mode = 'pan';
      this.grab = this.groundAt(rest.x, rest.y, this.cur.ty, new THREE.Vector3());
    }
  }

  _wheel(e) {
    e.preventDefault();
    this._cancelTween();
    this.onUserInput('wheel', e);
    const delta = e.deltaMode === 1 ? e.deltaY * 32 : e.deltaY;
    const factor = Math.exp(clamp(delta, -400, 400) * 0.0014);
    const old = this.goal.dist;
    const nd = clamp(old * factor, this.limits.minDist, this.limits.maxDist);
    // 朝光标位置缩放
    const g = this.groundAt(e.clientX, e.clientY, this.cur.ty, this._v);
    if (g && nd < old) {
      const k = 1 - nd / old;
      this.goal.tx += (g.x - this.goal.tx) * k;
      this.goal.tz += (g.z - this.goal.tz) * k;
      this._clampTarget(this.goal);
    }
    this.goal.dist = nd;
  }

  _key(e) {
    const tag = (e.target && e.target.tagName) || '';
    if (tag === 'INPUT' || tag === 'TEXTAREA' || e.metaKey || e.ctrlKey || e.altKey) return;
    const step = this.goal.dist * 0.08;
    const cs = Math.cos(this.goal.theta), sn = Math.sin(this.goal.theta);
    let used = true;
    switch (e.key) {
      case 'ArrowUp': this.goal.tx += -sn * step; this.goal.tz += -cs * step; break;
      case 'ArrowDown': this.goal.tx += sn * step; this.goal.tz += cs * step; break;
      case 'ArrowLeft': this.goal.tx += -cs * step; this.goal.tz += sn * step; break;
      case 'ArrowRight': this.goal.tx += cs * step; this.goal.tz += -sn * step; break;
      case '+': case '=': this.goal.dist = clamp(this.goal.dist * 0.85, this.limits.minDist, this.limits.maxDist); break;
      case '-': case '_': this.goal.dist = clamp(this.goal.dist * 1.18, this.limits.minDist, this.limits.maxDist); break;
      default: used = false;
    }
    if (used) {
      e.preventDefault();
      this._cancelTween();
      this._clampTarget(this.goal);
      this.onUserInput('key', e);
    }
  }

  _clampTarget(s) {
    s.tx = clamp(s.tx, -WORLD.w * 0.52, WORLD.w * 0.52);
    s.tz = clamp(s.tz, -WORLD.h * 0.55, WORLD.h * 0.55);
  }

  // ---------- 动画 ----------
  flyTo(view, dur = 1.8, onDone) {
    const from = { ...this.cur };
    const to = { ...this.cur, ...view };
    to.phi = clamp(to.phi, this.limits.minPhi, this.limits.maxPhi);
    to.dist = clamp(to.dist, this.limits.minDist, this.limits.maxDist);
    let dth = to.theta - from.theta;
    while (dth > Math.PI) dth -= Math.PI * 2;
    while (dth < -Math.PI) dth += Math.PI * 2;
    to.theta = from.theta + dth;
    this.tween = { t: 0, dur: Math.max(0.01, dur), from, to, onDone };
  }

  get animating() { return !!this.tween; }

  update(dt) {
    if (this.tween) {
      const tw = this.tween;
      tw.t = Math.min(1, tw.t + dt / tw.dur);
      const k = easeInOut(tw.t);
      for (const key of ['tx', 'ty', 'tz', 'theta', 'phi', 'dist']) {
        const v = tw.from[key] + (tw.to[key] - tw.from[key]) * k;
        this.cur[key] = v; this.goal[key] = v;
      }
      if (tw.t >= 1) {
        this.tween = null;
        if (tw.onDone) tw.onDone();
      }
    } else {
      const k = 1 - Math.exp(-dt * 13);
      for (const key of ['tx', 'ty', 'tz', 'theta', 'phi', 'dist']) {
        this.cur[key] += (this.goal[key] - this.cur[key]) * k;
      }
    }
    this.apply();
  }

  apply() {
    const s = this.cur;
    const sp = Math.sin(s.phi), cp = Math.cos(s.phi);
    this.camera.position.set(s.tx + s.dist * sp * Math.sin(s.theta), s.ty + s.dist * cp, s.tz + s.dist * sp * Math.cos(s.theta));
    this.camera.lookAt(s.tx, s.ty, s.tz);
    this.camera.updateMatrixWorld();
  }
}
