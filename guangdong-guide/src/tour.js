// 自动导览状态机：飞行 → 停留 → 下一站；末站结束后进入 done 并停在末站，不回首站
export class Tour {
  constructor({ stops, world, onChange, dwell = 5.0, flyDur = 1.5 }) {
    this.stops = stops;
    this.world = world;
    this.onChange = onChange || (() => {});
    this.dwell = dwell;
    this.flyDur = flyDur;
    this.index = -1;
    this.playing = false;
    this.phase = 'idle'; // idle | fly | dwell | done
    this.dwellLeft = 0;
    this.loops = 0;
  }

  get count() { return this.stops.length; }
  get current() { return this.index >= 0 ? this.stops[this.index] : null; }
  get progress() {
    if (this.phase === 'dwell') return Math.min(1, Math.max(0, 1 - this.dwellLeft / this.dwell));
    return 0;
  }

  _emit(type, extra) { this.onChange({ type, index: this.index, stop: this.current, playing: this.playing, phase: this.phase, ...extra }); }

  goto(i, { fly = true } = {}) {
    if (!this.count) return;
    const n = this.count;
    this.index = ((i % n) + n) % n;
    const s = this.stops[this.index];
    this.world.setActive(s.id);
    this.dwellLeft = this.dwell;
    const view = this.world.focusView(s.id);
    if (fly) {
      this.phase = 'fly';
      this.world.controls.flyTo(view, this.flyDur, () => {
        if (this.phase === 'fly') {
          this.phase = this.playing ? 'dwell' : 'idle';
          this._emit('arrive');
        }
      });
    } else {
      Object.assign(this.world.controls.cur, view);
      Object.assign(this.world.controls.goal, view);
      this.world.controls.tween = null;
      this.world.controls.apply();
      this.phase = this.playing ? 'dwell' : 'idle';
    }
    this._emit('stop');
  }

  play() {
    if (!this.count) return;
    this.playing = true;
    // 已到末站（含 done）或尚未开始时从第 1 站重新播放；暂停在中间站时继续当前站
    if (this.index < 0 || this.index >= this.count - 1) this.goto(0);
    else this.goto(this.index);
    this._emit('play');
  }

  pause(reason) {
    if (this.phase === 'dwell') this.phase = 'idle';
    if (this.phase === 'fly') {
      // 飞行中暂停：终止相机 tween 并落到当前站
      if (this.world.controls.tween) { this.world.controls.tween = null; this.world.controls.goal = { ...this.world.controls.cur }; }
      this.phase = 'idle';
    }
    if (this.phase === 'done') this.phase = 'idle';
    if (!this.playing && reason !== 'user') return;
    this.playing = false;
    this._emit('pause', { reason });
  }

  // 用户拖动/缩放地图时调用：停止自动推进，保留当前站
  interrupt() {
    if (this.phase !== 'idle' && this.phase !== 'done') { this.phase = 'idle'; this._emit('interrupt'); }
    if (this.playing) { this.playing = false; this._emit('pause', { reason: 'user' }); }
  }

  toggle() { if (this.playing) this.pause(); else this.play(); }
  next() { this.goto(this.index + 1); }
  prev() { this.goto(this.index <= 0 ? this.count - 1 : this.index - 1); }

  update(dt) {
    if (!this.playing || this.phase !== 'dwell') return;
    this.dwellLeft -= dt;
    if (this.dwellLeft > 0) return;
    if (this.index >= this.count - 1) {
      this.playing = false;
      this.phase = 'done';
      this.loops++;
      this._emit('end');
    } else {
      this.goto(this.index + 1);
    }
  }
}
