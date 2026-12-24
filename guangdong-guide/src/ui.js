// 广东侧栏、详情、导览控制条等 DOM 界面
import { TIERS, TIER_ORDER } from './config.js';

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const SVG = {
  play: '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M8 5.2v13.6a1 1 0 0 0 1.5.86l11-6.8a1 1 0 0 0 0-1.72l-11-6.8A1 1 0 0 0 8 5.2z" fill="currentColor"/></svg>',
  pause: '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><rect x="6" y="5" width="4.2" height="14" rx="1.2" fill="currentColor"/><rect x="13.8" y="5" width="4.2" height="14" rx="1.2" fill="currentColor"/></svg>',
};
const OBJECT_KIND_LABEL = {
  specific_building: '具体建筑',
  specific_structure: '具体构筑物',
  large_area: '大型景区 / 区域',
  heritage_structure: '历史遗产构筑物',
  ancient_route: '历史古道线路',
  natural_feature: '自然地貌',
};
const kindLabel = (k) => OBJECT_KIND_LABEL[k] || k || '代表点';

function haversineKm(lat1, lon1, lat2, lon2) {
  const R = 6371, toRad = Math.PI / 180;
  const dLat = (lat2 - lat1) * toRad, dLon = (lon2 - lon1) * toRad;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * toRad) * Math.cos(lat2 * toRad) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
}
function hostOf(u) {
  try { return new URL(u).hostname.replace(/^www\./, ''); } catch (_) { return u; }
}

export class UI {
  constructor({ data }) {
    this.data = data;
    this.stops = data.stops;
    this.meta = data.meta;
    this.anchor = data.meta.anchorCity;
    this.byId = new Map(this.stops.map((s) => [s.id, s]));
    this.$ = (id) => document.getElementById(id);
    this.app = this.$('app');
    this.sidebarOpen = true;
    this.tab = 'detail';
    this.filter = 'all';
    this.lastProg = -1;
    this._hudKey = '';
    this._buildLegend();
    this._buildList();
    this.renderIntro();
    this._bind();
  }

  _bind() {
    this.$('btn-collapse').addEventListener('click', () => this.setSidebar(false));
    this.$('btn-expand').addEventListener('click', () => this.setSidebar(true));
    for (const b of document.querySelectorAll('.tab')) b.addEventListener('click', () => this.setTab(b.dataset.tab));
    this.$('btn-play').addEventListener('click', () => this.cb.onPlayToggle && this.cb.onPlayToggle());
    this.$('btn-prev').addEventListener('click', () => this.cb.onPrev && this.cb.onPrev());
    this.$('btn-next').addEventListener('click', () => this.cb.onNext && this.cb.onNext());
    this.$('btn-zoom-in').addEventListener('click', () => this.cb.onZoom && this.cb.onZoom(-1));
    this.$('btn-zoom-out').addEventListener('click', () => this.cb.onZoom && this.cb.onZoom(1));
    this.$('btn-reset').addEventListener('click', () => this.cb.onReset && this.cb.onReset());
    this.$('tab-detail').addEventListener('click', (e) => {
      const t = e.target.closest('[data-act]');
      if (!t) return;
      if (t.dataset.act === 'play') this.cb.onPlayToggle && this.cb.onPlayToggle();
      if (t.dataset.act === 'locate' && this.cb.onLocate) this.cb.onLocate(t.dataset.id);
    });
    this.$('tab-list').addEventListener('click', (e) => {
      const chip = e.target.closest('[data-filter]');
      if (chip) { this.filter = chip.dataset.filter; this._applyFilter(); return; }
      const item = e.target.closest('.item');
      if (item && this.cb.onSelect) this.cb.onSelect(item.dataset.id);
    });
    window.addEventListener('keydown', (e) => {
      const tag = (e.target && e.target.tagName) || '';
      if (tag === 'INPUT' || tag === 'TEXTAREA' || e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === ' ' || e.code === 'Space') { e.preventDefault(); this.cb.onPlayToggle && this.cb.onPlayToggle(); }
      else if (e.key === ']' || e.key === '.') this.cb.onNext && this.cb.onNext();
      else if (e.key === '[' || e.key === ',') this.cb.onPrev && this.cb.onPrev();
      else if (e.key === 'Escape' && this.sidebarOpen) this.setSidebar(false);
    });
  }

  // ---------- 侧栏 ----------
  setSidebar(open, instant = false) {
    this.sidebarOpen = !!open;
    this.app.classList.toggle('is-collapsed', !open);
    this.app.classList.toggle('no-anim', !!instant);
    if (instant) requestAnimationFrame(() => this.app.classList.remove('no-anim'));
    this.$('btn-expand').hidden = open;
    this.$('btn-collapse').setAttribute('aria-expanded', String(open));
  }

  setTab(name) {
    this.tab = name;
    for (const b of document.querySelectorAll('.tab')) b.classList.toggle('is-on', b.dataset.tab === name);
    this.$('tab-detail').hidden = name !== 'detail';
    this.$('tab-list').hidden = name !== 'list';
  }

  _buildLegend() {
    const el = this.$('legend-rows');
    el.innerHTML = TIER_ORDER.map((k) => {
      const t = TIERS[k];
      const h = k === 'S' ? 26 : k === 'A' ? 18 : 11;
      return '<div class="lg-row"><span class="lg-pin" style="--c:' + t.color + ';--h:' + h + 'px"><i></i></span><b>' + k + '</b><span>' + esc(t.short) + '</span><em>' + (k === 'S' ? '最高' : k === 'A' ? '中' : '低') + '</em></div>';
    }).join('');
  }

  _buildList() {
    const counts = { S: 0, A: 0, B: 0 };
    for (const s of this.stops) counts[s.tier]++;
    const chips = [['all', '全部 ' + this.stops.length], ...TIER_ORDER.map((k) => [k, k + ' 级 ' + counts[k]])];
    let html = '<div class="list-tools">' + chips.map(([k, label]) => '<button type="button" class="chip" data-filter="' + k + '">' + label + '</button>').join('') + '</div>';
    this.stops.forEach((s, i) => { s._no = i + 1; });
    for (const k of TIER_ORDER) {
      const t = TIERS[k];
      const items = this.stops.filter((s) => s.tier === k);
      html += '<section class="lg" data-tier="' + k + '"><h3><i class="tier-dot" style="--c:' + t.color + '"></i>' + esc(t.name) + '<em>' + items.length + ' 站</em></h3>';
      for (const s of items) {
        const ph = this.data.photos[s.id];
        html += '<button type="button" class="item" data-id="' + s.id + '">'
          + '<span class="it-no">' + String(s._no).padStart(2, '0') + '</span>'
          + (ph && ph.thumb ? '<img class="it-thumb" src="' + ph.thumb + '" alt="" loading="lazy" decoding="async">' : '<span class="it-thumb it-ph"></span>')
          + '<span class="it-main"><b>' + esc(s.name) + '</b><em>' + esc(s.city + ' · ' + s.district) + '</em><span class="it-tag">' + esc(s.tagline) + '</span></span>'
          + '</button>';
      }
      html += '</section>';
    }
    this.$('tab-list').innerHTML = html;
    this._applyFilter();
  }

  _applyFilter() {
    for (const c of this.$('tab-list').querySelectorAll('.chip')) c.classList.toggle('is-on', c.dataset.filter === this.filter);
    for (const sec of this.$('tab-list').querySelectorAll('.lg')) sec.hidden = this.filter !== 'all' && sec.dataset.tier !== this.filter;
  }

  // ---------- 详情 ----------
  renderIntro() {
    const counts = { S: 0, A: 0, B: 0 };
    for (const s of this.stops) counts[s.tier]++;
    const cities = new Set(this.stops.map((s) => s.city)).size;
    const c = this.meta.counts;
    const d = this.meta.disclaimers;
    const el = this.$('tab-detail');
    el.innerHTML = '<article class="detail intro">'
      + '<div class="intro-hero"><div class="ih-mark">粤</div><h2>一张会发光的广东旅行沙盘</h2>'
      + '<p>真实地形起伏 + ' + this.stops.length + ' 个景点针柱，覆盖 ' + cities + ' 个地市。针柱越高、颜色越暖，级别越高。</p></div>'
      + '<div class="tier-cards">' + TIER_ORDER.map((k) => '<div class="tc" style="--c:' + TIERS[k].color + '"><b>' + k + '</b><span>' + esc(TIERS[k].short) + '</span><em>' + counts[k] + ' 站</em></div>').join('') + '</div>'
      + '<button type="button" class="cta" data-act="play">' + SVG.play + '<span>开始自动导览</span></button>'
      + '<ul class="howto"><li><b>左键拖动</b>平移地图，<b>滚轮</b>缩放，<b>右键拖动</b>旋转视角</li><li>点击针柱或「全部景点」查看任意一站</li><li>导览到站时，该针柱会发光并泛起地面涟漪</li><li>空格键 播放/暂停，[ ] 键切换上下站</li></ul>'
      + '<section class="src-box"><h3>真实地理数据（本项目独立获取）</h3><ul class="src-list">'
      + '<li>地形：Mapzen Terrarium 实际 DEM 瓦片（z9 + z10），高程解码 R*256+G+B/256-32768</li>'
      + '<li>边界：DataV 广东及 21 地市 GCJ-02 原始数据转 WGS84，Shapely 校验</li>'
      + '<li>水系 / 地名 / 公园：OpenFreeMap z10 MVT（' + c.places + ' 个地名、' + c.rivers + ' 条河流、' + c.lakes + ' 个湖泊面、' + c.peaks + ' 座山峰、' + c.parkPolygons + ' 个公园面），裁剪至广东边界</li>'
      + '<li>照片：Wikimedia Commons 实景 ' + (this.stops.length - c.unconfirmedLicencePhotos) + ' 张（开放许可 / 公有领域）+ 连州地下河景区官网 1 张（授权未确认）</li></ul></section>'
      + '<aside class="licence-warning"><b>照片许可警示 · 非法律意见</b>' + esc(d.licence) + ' ' + esc(d.checkedMeaning) + '</aside>'
      + '<aside class="licence-warning is-info"><b>动态信息与定位提示</b>' + esc(d.dynamicInfo) + ' ' + esc(d.coords) + '</aside>'
      + '<p class="fine">数据来源：DataV.GeoAtlas（边界）、Mapzen / AWS Terrain Tiles（地形）、OpenFreeMap / OpenStreetMap 贡献者（矢量图层）、Wikimedia Commons 与景区官网（照片）。</p>'
      + '</article>';
    el.scrollTop = 0;
  }

  renderDetail(stop) {
    const el = this.$('tab-detail');
    const t = TIERS[stop.tier];
    const ph = this.data.photos[stop.id];
    const km = Math.round(haversineKm(stop.lat, stop.lon, this.anchor.lat, this.anchor.lon));
    const coord = stop.lat.toFixed(5) + '°N · ' + stop.lon.toFixed(5) + '°E';
    const d = this.meta.disclaimers;
    let html = '<article class="detail" data-id="' + stop.id + '" data-object-kind="' + esc(stop.objectKind) + '">'
      + '<div class="d-top"><span class="badge" style="--c:' + t.color + '">' + t.key + ' 级 · ' + esc(t.short) + '</span><span class="d-idx">第 ' + String(stop._no).padStart(2, '0') + ' 站 / 共 ' + this.stops.length + ' 站</span></div>'
      + '<h2 class="d-name">' + esc(stop.name) + '<small>' + esc(stop.nameEn || '') + '</small></h2>'
      + '<p class="d-tag">' + esc(stop.tagline) + '</p>';
    if (ph && ph.full) {
      html += '<figure class="d-photo"><img src="' + ph.full + '" alt="' + esc(stop.name) + ' 实拍照片" data-photo-id="' + stop.id + '">'
        + '<figcaption>' + (ph.unconfirmedLicence ? '<span class="cap-tag is-warn">授权未确认</span>' : '<span class="cap-tag">实拍</span>')
        + '<span class="cap-text">' + esc(ph.caption) + '</span></figcaption></figure>';
    } else {
      html += '<figure class="d-photo d-photo-ph"><div class="ph-text">' + esc(stop.name) + '</div></figure>';
    }
    html += '<p class="d-summary">' + esc(stop.summary) + '</p>'
      + '<section class="d-sec d-where" data-object-kind="' + esc(stop.objectKind) + '" data-lon="' + stop.lon + '" data-lat="' + stop.lat + '"><h3>在哪</h3>'
      + '<div class="where"><div><b>' + esc(stop.city + ' · ' + stop.district) + '</b><span class="where-coord">' + coord + '</span></div>'
      + '<button type="button" class="mini" data-act="locate" data-id="' + stop.id + '">在地图上定位</button></div>'
      + '<p class="where-note"><b>代表点类型：</b>' + esc(kindLabel(stop.objectKind)) + '（' + esc(stop.objectKind) + '）。<b>范围：</b>' + esc(stop.point.scope) + '</p>'
      + '<p class="where-note"><b>代表点用途：</b>' + esc(stop.point.purpose) + '；<b>来源：</b>' + esc(stop.point.source) + '。</p>'
      + '<p class="where-note"><b>坐标来源：</b>' + esc(stop.coordSource) + '。' + esc(stop.coordNotes) + '</p>'
      + '<p class="where-note">位于' + esc(stop.city) + '，距广州约 ' + km + ' 公里（直线）。' + esc(stop.point.navigation) + ' WGS84 经纬仅作省域示意，不代表建筑入口，亦非米级导航。</p></section>'
      + '<section class="d-sec"><h3>主要看点</h3><ul class="hl">' + (stop.highlights || []).map((h) => '<li>' + esc(h) + '</li>').join('') + '</ul></section>'
      + '<section class="d-sec"><h3>游玩贴士</h3><ul class="tips">' + (stop.tips || []).map((h) => '<li>' + esc(h) + '</li>').join('') + '</ul></section>'
      + '<section class="d-sec facts">'
      + '<div class="fact" data-field="bestSeason"><b>最佳季节</b><span>' + esc(stop.bestSeason) + '</span></div>'
      + '<div class="fact" data-field="duration"><b>建议时长</b><span>' + esc(stop.duration) + '</span></div>'
      + '<div class="fact" data-field="hours"><b>开放时间</b><span>' + esc(stop.hours) + '</span></div>'
      + '<div class="fact" data-field="ticket"><b>票价（动态）</b><span>' + esc(stop.ticket) + '</span></div>'
      + '<div class="fact" data-field="booking"><b>预约须知</b><span>' + esc(stop.booking) + '</span></div>'
      + '<div class="fact" data-field="transport"><b>交通</b><span>' + esc(stop.transport) + '</span></div>'
      + '<p class="fact-note">' + esc(d.dynamicInfo) + '</p>'
      + '</section>';
    if (ph && ph.full) {
      const lic = ph.licenseUrl
        ? '<a class="photo-license-link" href="' + esc(ph.licenseUrl) + '" target="_blank" rel="noopener noreferrer">' + esc(ph.license) + '</a>'
        : '<span class="photo-license-text">' + esc(ph.license) + '</span>';
      const wTxt = (ph.unconfirmedLicence ? '<span class="lw-strong">授权未确认：公开再利用前须先获得权利人许可。</span> ' : '') + esc(ph.licenceCaution);
      html += '<footer class="d-foot"><section class="photo-credit" data-photo-id="' + stop.id + '" data-license-confirmed="' + (ph.unconfirmedLicence ? 'false' : 'true') + '">'
        + '<h3>照片 · 原图标题 / 作者 / 许可</h3>'
        + '<p class="photo-title">' + esc(ph.title) + '</p>'
        + '<p class="photo-author">摄影作者：' + esc(ph.artist) + '</p>'
        + '<p class="photo-license">许可：' + lic + ' · <a class="photo-source" href="' + esc(ph.pageUrl) + '" target="_blank" rel="noopener noreferrer">' + esc(ph.sourceLabel) + '</a></p>'
        + '<p class="photo-check">' + esc(ph.visualSubject) + '；JPEG 已解码（' + ph.decoded.width + '×' + ph.decoded.height + '）；已作画面 / 地点 / 元数据核验（checked 仅表示核验，不等于分发授权）。</p>'
        + '</section><aside class="licence-warning" id="licence-warning"><b>照片许可警示 · 非法律意见</b>' + wTxt + '</aside>'
        + '<p class="src-line"><b>资料来源</b>' + (stop.sources || []).map((u) => '<a href="' + esc(u) + '" target="_blank" rel="noopener noreferrer">' + esc(hostOf(u)) + '</a>').join(' · ') + '</p></footer>';
    } else {
      html += '<footer class="d-foot"><p class="src-line"><b>资料来源</b>' + (stop.sources || []).map((u) => '<a href="' + esc(u) + '" target="_blank" rel="noopener noreferrer">' + esc(hostOf(u)) + '</a>').join(' · ') + '</p></footer>';
    }
    html += '</article>';
    el.innerHTML = html;
    el.scrollTop = 0;
  }

  // ---------- 导览条 ----------
  updateHud(tour) {
    const play = this.$('btn-play');
    const label = tour.playing ? '暂停导览' : (tour.phase === 'done' ? '重播导览' : (tour.index >= 0 ? '继续导览' : '播放导览'));
    const key = tour.playing + '|' + label;
    if (play.dataset.state !== String(tour.playing) || this._btnKey !== key) {
      play.dataset.state = String(tour.playing);
      this._btnKey = key;
      play.innerHTML = (tour.playing ? SVG.pause : SVG.play) + '<span class="txt">' + label + '</span>';
      play.classList.toggle('is-on', tour.playing);
    }
    const cur = tour.current;
    const hudKey = tour.index + '|' + this.stops.length;
    if (this._hudKey !== hudKey) {
      this._hudKey = hudKey;
      this.$('counter').textContent = cur ? String(tour.index + 1).padStart(2, '0') + ' / ' + String(this.stops.length).padStart(2, '0') : '-- / ' + String(this.stops.length).padStart(2, '0');
      this.$('stop-name').textContent = cur ? cur.name : '全景';
      for (const it of this.$('tab-list').querySelectorAll('.item')) it.classList.toggle('is-on', !!cur && it.dataset.id === cur.id);
    }
    const p = tour.playing ? tour.progress : 0;
    const w = Math.round(p * 1000) / 10;
    if (w !== this.lastProg) { this.lastProg = w; this.$('prog').style.width = w + '%'; }
  }

  toast(msg) {
    const t = this.$('toast');
    t.textContent = msg;
    t.classList.add('is-on');
    clearTimeout(this._tt);
    this._tt = setTimeout(() => t.classList.remove('is-on'), 2200);
  }

  hideLoading() {
    const l = this.$('loading');
    l.classList.add('is-gone');
    setTimeout(() => { l.hidden = true; }, 500);
  }

  showError(msg) {
    const l = this.$('loading');
    l.hidden = false;
    l.classList.remove('is-gone');
    l.querySelector('.ld-sub').textContent = msg;
  }
}
