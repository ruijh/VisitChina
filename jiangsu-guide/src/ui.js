// 界面：侧栏详情/目录、导览条、图例、工具条、图层开关、许可警示、键盘
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"' : '&quot;' }[c]));

export function createUI(data, order, handlers) {
  const $ = (s) => document.querySelector(s);
  const panel = $('#panel');
  const reopen = $('#reopen');
  const detail = $('#view-detail');
  const listView = $('#view-list');
  const tabs = [...document.querySelectorAll('#panel .tabs button')];
  const playBtn = $('#t-play');
  const stEl = $('#t-st');
  const progEl = $('#t-prog');
  const toastEl = $('#toast');

  const byId = new Map(data.attractions.map((a) => [a.id, a]));
  const stops = order.map((id) => byId.get(id)).filter(Boolean);
  const indexOf = (id) => stops.findIndex((s) => s.id === id);
  const shortLevel = (lv) => String(lv || '').split(/[；;，,（(]/)[0].trim().slice(0, 12);
  const KEY = ['S', 'A', 'B'];

  // ---------------- 图片许可提示 ----------------
  const unconfirmed = data.attractions.filter((a) => a.photo && a.photo.licenseStatus === 'unconfirmed');
  const licWarning = (unconfirmed[0] && unconfirmed[0].photo.licenseWarning) || '授权未确认：公开再利用前须先获得权利人许可。本图仅用于地点示意，页面与数据保留来源记录。';
  const unconfirmedNames = unconfirmed.map((a) => a.name);
  const bannerEl = $('#license-banner');
  if (bannerEl) {
    bannerEl.innerHTML = unconfirmed.length
      ? `<b>图片许可提示</b>：${unconfirmedNames.map(esc).join('、')}（${unconfirmed.length} 站）图片授权未确认。${esc(licWarning)}`
      : '';
  }

  // ---------------- 图例 ----------------
  const counts = { S: 0, A: 0, B: 0 };
  for (const a of data.attractions) counts[a.tier]++;
  $('#legend').innerHTML = KEY.map((k) => {
    const t = data.tiers[k];
    const h = k === 'S' ? 18 : k === 'A' ? 12 : 7;
    return `<div class="row" style="--c:${t.color}"><i class="bar" style="height:${h}px"></i><b>${t.label}</b><span>${t.desc} · ${counts[k]} 处</span></div>`;
  }).join('');

  const cr = data.credits || {};
  $('#credits').textContent = `边界：高德 DataV（GCJ-02 转 WGS84） · 地形：Mapzen Terrarium（起伏为夸张示意） · 水系与地名：© OpenStreetMap 贡献者（ODbL） · 照片：逐站标注作者与许可来源${unconfirmed.length ? ' · 图片授权未确认（' + unconfirmedNames.join('、') + '）：' + licWarning : ''}`;

  // ---------------- 目录（带缩略图、等级徽标，可按等级筛选） ----------------
  listView.innerHTML = `<div id="license-note" role="note">${unconfirmed.length
    ? `<b>许可提示</b>：${unconfirmedNames.map(esc).join('、')}（${unconfirmed.length} 站）图片授权未确认。${esc(licWarning)}`
    : ''}</div>` + `<div id="list-filter" role="group" aria-label="按等级筛选">${
    ['全部', ...KEY].map((k) => `<button data-filter="${k}" class="${k === '全部' ? 'on' : ''}"${k !== '全部' ? ` style="--c:${data.tiers[k].color}"` : ''}>${k === '全部' ? '全部' : `${k} ${data.tiers[k].label}`}</button>`).join('')
  }</div>` + KEY.map((k) => {
    const t = data.tiers[k];
    const items = stops.map((s, i) => ({ s, i })).filter((x) => x.s.tier === k);
    return `<div class="group" data-tier="${k}"><h3 style="--c:${t.color}"><i></i>${t.label} · ${t.desc}（${items.length}）</h3><div class="items">${
      items.map(({ s, i }) => {
        const un = s.photo && s.photo.licenseStatus === 'unconfirmed';
        return `<button class="item${un ? ' unconfirmed' : ''}" data-id="${s.id}" data-license="${s.photo ? s.photo.licenseStatus : ''}" style="--c:${t.color}" title="${esc(s.summary)}">${
          s.photo && s.photo.src
            ? `<span class="thumb"><img src="${s.photo.src}" alt="" decoding="async"></span>`
            : '<span class="thumb empty"></span>'
        }<span class="tx"><span class="ln1"><span class="n">${i + 1}</span><span class="nm">${esc(s.name)}</span><b class="tg">${s.tier}</b>${un ? '<b class="lic-badge">授权未确认</b>' : ''}</span><span class="ln2">${esc(s.city.replace('市', ''))}${s.county ? ' · ' + esc(s.county) : ''}${shortLevel(s.level) ? ' · ' + esc(shortLevel(s.level)) : ''}</span></span></button>`;
      }).join('')
    }</div></div>`;
  }).join('');
  $('#list-filter').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-filter]');
    if (!b) return;
    const f = b.dataset.filter;
    for (const x of $('#list-filter').querySelectorAll('button')) x.classList.toggle('on', x === b);
    for (const g of listView.querySelectorAll('.group')) g.classList.toggle('hide', f !== '全部' && g.dataset.tier !== f);
  });
  listView.addEventListener('click', (e) => {
    const b = e.target.closest('.item');
    if (b) handlers.onPick(b.dataset.id, true);
  });

  // ---------------- 详情 ----------------
  let currentId = null;

  function renderDetail(a) {
    if (!a) return;
    currentId = a.id;
    const t = data.tiers[a.tier];
    const ph = a.photo || {};
    const prac = a.practical || {};
    const un = ph.licenseStatus === 'unconfirmed';
    const rows = [
      ['门票', prac.ticket], ['预约', prac.booking], ['开放时间', prac.hours], ['最佳季节', prac.bestSeason],
      ['交通', prac.transport], ['建议时长', prac.duration]
    ].filter((r) => r[1]);

    detail.dataset.station = a.id;
    detail.dataset.license = ph.licenseStatus || '';
    detail.innerHTML = `
      <figure class="photo${un ? ' unconfirmed' : ''}" style="--c:${t.color}">
        <div class="frame">
          <img id="ph-img" alt="${esc(a.name)} 实景照片">
          <span class="tier-flag">${t.label} · ${a.tier} 级</span>
        </div>
        <figcaption>📷 ${esc(ph.artist)} · ${esc(ph.license)} · <a href="${esc(ph.page)}" target="_blank" rel="noopener noreferrer">图片来源</a>${ph.note ? ' · ' + esc(ph.note) : ''}</figcaption>
        ${un ? `<div class="lic-warn" role="alert"><b>授权警示</b> ${esc(ph.licenseWarning)}（权利人：${esc(ph.artist)}，来源：<a href="${esc(ph.page)}" target="_blank" rel="noopener noreferrer">${esc(ph.page)}</a>）</div>` : ''}
      </figure>
      <div class="head">
        <h2>${esc(a.name)}</h2>
        <p class="loc">${esc(a.city)}${a.county ? ' · ' + esc(a.county) : ''} · ${a.lat.toFixed(4)}°N, ${a.lng.toFixed(4)}°E</p>
        ${a.level ? `<p class="level">${esc(a.level)}</p>` : ''}
        <p class="lic-tag${un ? ' warn' : ' ok'}">${un ? '图片授权状态：授权未确认（公开再利用前须先获得权利人许可）' : '图片授权状态：开放许可（' + esc(ph.license) + '）'}</p>
      </div>
      ${a.summary ? `<p class="summary">${esc(a.summary)}</p>` : ''}
      <div class="sec"><h3>主要看点</h3><ul>${(a.highlights || []).map((h) => `<li>${esc(h)}</li>`).join('')}</ul></div>
      <div class="sec rep"><h3>代表点说明</h3>
        <dl class="prac rep"><dt>代表点类型</dt><dd>${esc(a.objectKind)}</dd><dt>定位精度</dt><dd>${esc(a.coordAccuracy)}</dd></dl>
        <p class="note">${esc(a.coordNotes)}</p>
      </div>
      <div class="sec tips"><h3>游玩 Tips</h3><ul>${(a.tips || []).map((h) => `<li>${esc(h)}</li>`).join('')}</ul></div>
      ${rows.length ? `<div class="sec"><h3>实用信息</h3><dl class="prac info">${rows.map((r) => `<dt>${r[0]}</dt><dd>${esc(r[1])}</dd>`).join('')}</dl><p class="disclaimer">以上票价、预约、开放时间、交通、最佳季节与建议时长均为整理参考，可能随季节、活动或政策调整，以官方当日公告为准。</p></div>` : ''}
      <p class="srcs">定位来源：<a href="${esc(a.coordSource)}" target="_blank" rel="noopener noreferrer">${esc(a.coordSource)}</a></p>
      ${(a.sources || []).length ? `<p class="srcs">资料来源：${a.sources.map((u) => `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(u.replace(/^https?:\/\/(www\.)?/, '').slice(0, 42))}</a>`).join(' · ')}</p>` : ''}
      <div class="pager"><button id="d-prev">← 上一站</button><button id="d-next">下一站 →</button></div>
    `;
    const img = detail.querySelector('#ph-img');
    if (img && ph) {
      img.addEventListener('load', () => img.classList.add('ready'), { once: true });
      img.addEventListener('error', () => { img.replaceWith(Object.assign(document.createElement('div'), { className: 'ph', textContent: '照片加载失败' })); }, { once: true });
      img.src = ph.src;
    }
    detail.querySelector('#d-prev').addEventListener('click', () => handlers.onStep(-1));
    detail.querySelector('#d-next').addEventListener('click', () => handlers.onStep(1));
    detail.parentElement.scrollTop = 0;
    for (const b of listView.querySelectorAll('.item')) b.classList.toggle('on', b.dataset.id === a.id);
  }

  // ---------------- 标签页 / 侧栏 ----------------
  function setTab(name) {
    for (const b of tabs) b.classList.toggle('on', b.dataset.tab === name);
    detail.classList.toggle('on', name === 'detail');
    listView.classList.toggle('on', name === 'list');
  }
  for (const b of tabs) b.addEventListener('click', () => setTab(b.dataset.tab));

  let panelOpen = true;
  function setPanelOpen(open) {
    panelOpen = open;
    panel.classList.toggle('closed', !open);
    document.getElementById('app').classList.toggle('panel-closed', !open);
    reopen.classList.toggle('show', !open);
    panel.setAttribute('aria-hidden', String(!open));
    handlers.onPanelToggle?.(open);
  }
  $('#btn-close').addEventListener('click', () => setPanelOpen(false));
  reopen.addEventListener('click', () => setPanelOpen(true));

  // ---------------- 导览条 ----------------
  $('#t-prev').addEventListener('click', () => handlers.onStep(-1));
  $('#t-next').addEventListener('click', () => handlers.onStep(1));
  playBtn.addEventListener('click', () => handlers.onTogglePlay());

  function setTourState({ on, paused, index, total }) {
    if (!on) {
      playBtn.textContent = '▶ 开始导览';
      stEl.innerHTML = `共 <b>${total}</b> 站`;
      progEl.style.width = '0%';
      return;
    }
    playBtn.textContent = paused ? '▶ 继续导览' : '⏸ 暂停';
    const s = stops[index];
    stEl.innerHTML = `第 <b>${index + 1}</b> / ${total} 站${s ? ' · <b>' + esc(s.name) + '</b>' : ''}`;
  }

  // ---------------- 工具条 / 图层开关 ----------------
  $('#btn-zoom-in').addEventListener('click', () => handlers.onZoom(-1));
  $('#btn-zoom-out').addEventListener('click', () => handlers.onZoom(1));
  $('#btn-reset').addEventListener('click', () => handlers.onReset());
  const layerBtns = [...document.querySelectorAll('#layers button')];
  for (const b of layerBtns) {
    b.addEventListener('click', () => setLayer(b.dataset.layer, !b.classList.contains('on')));
  }
  function setLayer(name, on) {
    for (const b of layerBtns) {
      if (b.dataset.layer !== name) continue;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', String(on));
      handlers.onLayer?.(name, on);
    }
  }

  // ---------------- 键盘 ----------------
  window.addEventListener('keydown', (e) => {
    if (e.target && /INPUT|TEXTAREA/.test(e.target.tagName)) return;
    if (e.key === 'ArrowRight') { handlers.onStep(1); e.preventDefault(); }
    else if (e.key === 'ArrowLeft') { handlers.onStep(-1); e.preventDefault(); }
    else if (e.key === ' ') { handlers.onTogglePlay(); e.preventDefault(); }
    else if (e.key === 'Escape' && panelOpen) setPanelOpen(false);
  });

  // ---------------- 提示 ----------------
  let toastTimer = 0;
  function toast(msg, ms = 2200) {
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), ms);
  }

  return {
    stops, indexOf, renderDetail, setTab, setPanelOpen, setTourState, toast, setLayer,
    unconfirmed: unconfirmedNames, licenseWarning: licWarning,
    reset() { handlers.onReset(); },
    get panelOpen() { return panelOpen; },
    get currentId() { return currentId; },
    setProgress(p) { progEl.style.width = Math.max(0, Math.min(1, p)) * 100 + '%'; },
    photoState() {
      const img = detail.querySelector('#ph-img');
      const cap = detail.querySelector('figcaption');
      const warn = detail.querySelector('.lic-warn');
      return {
        stationId: detail.dataset.station || '',
        licenseStatus: detail.dataset.license || '',
        hasImg: !!img,
        loaded: !!img && img.complete && img.naturalWidth > 0,
        w: img ? img.naturalWidth : 0,
        h: img ? img.naturalHeight : 0,
        caption: cap ? cap.textContent.trim() : '',
        hasWarn: !!warn,
        warnText: warn ? warn.textContent.trim() : '',
        detailText: detail.textContent || ''
      };
    }
  };
}
