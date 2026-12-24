// 相机控制：左键/单指平移、滚轮/双指缩放、右键或 Ctrl+拖拽旋转，全部带阻尼
import * as THREE from 'three';

const LIM = { minDist: 24, maxDist: 300, minPhi: 0.34, maxPhi: 1.32, x: 60, z: 54 };

export function createControls(camera, dom, hooks = {}) {
  const cur = { target: new THREE.Vector3(0, 0.6, 2), dist: 138, theta: -0.3, phi: 0.92 };
  const goal = { target: cur.target.clone(), dist: cur.dist, theta: cur.theta, phi: cur.phi };

  const clampGoal = () => {
    goal.dist = Math.min(LIM.maxDist, Math.max(LIM.minDist, goal.dist));
    goal.phi = Math.min(LIM.maxPhi, Math.max(LIM.minPhi, goal.phi));
    goal.target.x = Math.min(LIM.x, Math.max(-LIM.x, goal.target.x));
    goal.target.z = Math.min(LIM.z, Math.max(-LIM.z, goal.target.z));
  };

  function nearestAngle(from, to) {
    let d = (to - from) % (Math.PI * 2);
    if (d > Math.PI) d -= Math.PI * 2;
    if (d < -Math.PI) d += Math.PI * 2;
    return from + d;
  }

  function applyCamera() {
    const sp = Math.sin(cur.phi), cp = Math.cos(cur.phi);
    camera.position.set(
      cur.target.x + cur.dist * sp * Math.sin(cur.theta),
      cur.target.y + cur.dist * cp,
      cur.target.z + cur.dist * sp * Math.cos(cur.theta)
    );
    camera.lookAt(cur.target);
    camera.updateMatrixWorld();
  }

  const fwd = new THREE.Vector3();
  const right = new THREE.Vector3();
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  const tmp = new THREE.Vector3();

  function groundAt(cx, cy) {
    const r = dom.getBoundingClientRect();
    ndc.set(((cx - r.left) / r.width) * 2 - 1, -((cy - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    plane.constant = -cur.target.y;
    return ray.ray.intersectPlane(plane, tmp) ? tmp.clone() : null;
  }

  function unitsPerPx() {
    const fov = (camera.fov * Math.PI) / 180;
    return (2 * cur.dist * Math.tan(fov / 2)) / Math.max(1, dom.clientHeight);
  }

  function panBy(dx, dy) {
    camera.getWorldDirection(fwd);
    fwd.y = 0;
    if (fwd.lengthSq() < 1e-6) fwd.set(0, 0, -1);
    fwd.normalize();
    right.set(-fwd.z, 0, fwd.x);
    const u = unitsPerPx();
    goal.target.x += (-right.x * dx + fwd.x * dy) * u;
    goal.target.z += (-right.z * dx + fwd.z * dy) * u;
    clampGoal();
  }

  function zoomBy(factor, cx, cy) {
    const before = cx !== undefined ? groundAt(cx, cy) : null;
    const prev = goal.dist;
    goal.dist = Math.min(LIM.maxDist, Math.max(LIM.minDist, goal.dist * factor));
    if (before && prev > 0) {
      const f = 1 - goal.dist / prev;
      goal.target.x += (before.x - cur.target.x) * f;
      goal.target.z += (before.z - cur.target.z) * f;
    }
    clampGoal();
  }

  function rotateBy(dx, dy) {
    goal.theta -= dx * 0.0055;
    goal.phi -= dy * 0.0045;
    clampGoal();
  }

  // ---------------- 指针事件 ----------------
  const pointers = new Map();
  let mode = null;
  let downInfo = null;
  let pinch = null;

  function onDown(e) {
    try { dom.setPointerCapture(e.pointerId); } catch (_) { /* 忽略 */ }
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    hooks.onUserInput?.('down');
    if (pointers.size === 1) {
      const rotate = e.button === 2 || e.button === 1 || e.ctrlKey || e.shiftKey;
      mode = rotate ? 'rotate' : 'pan';
      downInfo = { x: e.clientX, y: e.clientY, t: performance.now(), moved: 0, button: e.button };
      dom.classList.add('dragging');
    } else if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      pinch = {
        d: Math.hypot(a.x - b.x, a.y - b.y),
        ang: Math.atan2(b.y - a.y, b.x - a.x),
        mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2
      };
      mode = 'pinch';
      downInfo = null;
    }
  }

  function onMove(e) {
    const p = pointers.get(e.pointerId);
    if (!p) { hooks.onHover?.(e.clientX, e.clientY); return; }
    const dx = e.clientX - p.x, dy = e.clientY - p.y;
    p.x = e.clientX; p.y = e.clientY;
    if (mode === 'pinch' && pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y);
      const ang = Math.atan2(b.y - a.y, b.x - a.x);
      const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      if (pinch.d > 0 && d > 0) zoomBy(pinch.d / d, mx, my);
      let da = ang - pinch.ang;
      if (da > Math.PI) da -= Math.PI * 2;
      if (da < -Math.PI) da += Math.PI * 2;
      goal.theta += da;
      panBy(mx - pinch.mx, my - pinch.my);
      pinch = { d, ang, mx, my };
      return;
    }
    if (downInfo) downInfo.moved += Math.abs(dx) + Math.abs(dy);
    if (mode === 'pan') panBy(dx, dy);
    else if (mode === 'rotate') rotateBy(dx, dy);
    hooks.onUserInput?.('move');
  }

  function onUp(e) {
    if (!pointers.has(e.pointerId)) return;
    pointers.delete(e.pointerId);
    try { dom.releasePointerCapture(e.pointerId); } catch (_) { /* 忽略 */ }
    if (downInfo && downInfo.moved < 6 && performance.now() - downInfo.t < 600 && e.button === 0) {
      hooks.onClick?.(e.clientX, e.clientY);
    }
    if (pointers.size === 0) {
      mode = null;
      downInfo = null;
      pinch = null;
      dom.classList.remove('dragging');
    } else if (pointers.size === 1) {
      mode = 'pan';
      const p = [...pointers.values()][0];
      downInfo = { x: p.x, y: p.y, t: performance.now(), moved: 99, button: 0 };
      pinch = null;
    }
  }

  function onWheel(e) {
    e.preventDefault();
    hooks.onUserInput?.('wheel');
    const dy = e.deltaMode === 1 ? e.deltaY * 32 : e.deltaY;
    zoomBy(Math.exp(Math.max(-260, Math.min(260, dy)) * 0.0011), e.clientX, e.clientY);
  }

  function onDbl(e) {
    const g = groundAt(e.clientX, e.clientY);
    if (!g) return;
    hooks.onUserInput?.('dbl');
    goal.target.set(g.x, cur.target.y, g.z);
    goal.dist = Math.max(LIM.minDist, goal.dist * 0.62);
    clampGoal();
  }

  dom.addEventListener('pointerdown', onDown);
  dom.addEventListener('pointermove', onMove);
  dom.addEventListener('pointerup', onUp);
  dom.addEventListener('pointercancel', onUp);
  dom.addEventListener('pointerleave', () => hooks.onHover?.(-1, -1));
  dom.addEventListener('wheel', onWheel, { passive: false });
  dom.addEventListener('dblclick', onDbl);
  dom.addEventListener('contextmenu', (e) => e.preventDefault());

  return {
    cur, goal,
    update(dt) {
      const k = 1 - Math.exp(-dt * 8.5);
      cur.target.lerp(goal.target, k);
      cur.dist += (goal.dist - cur.dist) * k;
      cur.theta += (goal.theta - cur.theta) * k;
      cur.phi += (goal.phi - cur.phi) * k;
      // 精确收敛：差值足够小就直接取目标值，避免指数逼近带来的永久微动
      if (cur.target.distanceToSquared(goal.target) < 1e-6) cur.target.copy(goal.target);
      if (Math.abs(goal.dist - cur.dist) < 1e-3) cur.dist = goal.dist;
      if (Math.abs(goal.theta - cur.theta) < 1e-4) cur.theta = goal.theta;
      if (Math.abs(goal.phi - cur.phi) < 1e-4) cur.phi = goal.phi;
      applyCamera();
    },
    setGoal(o) {
      if (o.target) goal.target.copy(o.target);
      if (o.dist !== undefined) goal.dist = o.dist;
      if (o.theta !== undefined) goal.theta = nearestAngle(cur.theta, o.theta);
      if (o.phi !== undefined) goal.phi = o.phi;
      clampGoal();
    },
    snap() {
      cur.target.copy(goal.target);
      cur.dist = goal.dist; cur.theta = goal.theta; cur.phi = goal.phi;
      applyCamera();
    },
    snapTo(o) {
      this.setGoal(o);
      this.snap();
    },
    zoomBy, rotateBy, panBy, groundAt, nearestAngle,
    reset() {
      goal.target.set(0, 0.6, 2);
      goal.dist = 138;
      goal.theta = nearestAngle(cur.theta, -0.3);
      goal.phi = 0.92;
      clampGoal();
    },
    state() {
      return {
        target: [cur.target.x, cur.target.y, cur.target.z],
        dist: cur.dist, theta: cur.theta, phi: cur.phi,
        goalDist: goal.dist,
        goalTarget: [goal.target.x, goal.target.y, goal.target.z],
        settled:
          cur.target.distanceToSquared(goal.target) < 1e-6 &&
          Math.abs(goal.dist - cur.dist) < 1e-3 &&
          Math.abs(goal.theta - cur.theta) < 1e-4 &&
          Math.abs(goal.phi - cur.phi) < 1e-4
      };
    }
  };
}
