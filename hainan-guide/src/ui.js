// 界面：侧栏详情/目录、导览条、图例、工具条、图层开关、键盘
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
  // 等级名只取第一段（如「世界文化与自然遗产（UNESCO，1990）；国家5A级…」→「世界文化与自然遗产」）
  const shortLevel = (lv) => String(lv || '').split(/[；;，,（(]/)[0].trim().slice(0, 12);
  const KEY = ['S', 'A', 'B'];

  // ---------------- 图例 ----------------
  const counts = { S: 0, A: 0, B: 0 };
  for (const a of data.attractions) counts[a.tier]++;
  $('#legend').innerHTML = KEY.map((k) => {
    const t = data.tiers[k];
    const h = k === 'S' ? 18 : k === 'A' ? 12 : 7;
    return `<div class="row" style="--c:${t.color}"><i class="bar" style="height:${h}px"></i><b>${t.label}</b><span>${t.desc} · ${counts[k]} 处</span></div>`;
  }).join('');

  const cr = data.credits || {};
  $('#credits').textContent = [
    cr.boundary && `边界：${cr.boundary}`,
    cr.dem && `地形：${cr.dem}（起伏为夸张示意）`,
    cr.water && `水系、地名与坐标：${cr.water}`,
    cr.photo && `照片：${cr.photo}`
  ].filter(Boolean).join(' · ') || '地图资料及图片作者、来源与授权见单站标注';
  const CREDIT_NOTE = ' ｜ 动态信息提示：票价、预约、开放时间、交通与季节建议均为参考口径，以官方当日公告为准；代表点为片区/景区级位置，非精确入口或米级导航点；照片许可与授权警示见单站详情。';
  $('#credits').textContent += CREDIT_NOTE;

  // ---------------- 目录（带缩略图、等级徽标，可按等级筛选） ----------------
  listView.innerHTML = `<div id="list-filter" role="group" aria-label="按等级筛选">${
    ['全部', ...KEY].map((k) => `<button data-filter="${k}" class="${k === '全部' ? 'on' : ''}"${k !== '全部' ? ` style="--c:${data.tiers[k].color}"` : ''}>${k === '全部' ? '全部' : `${k} ${data.tiers[k].label}`}</button>`).join('')
  }</div>` + KEY.map((k) => {
    const t = data.tiers[k];
    const items = stops.map((s, i) => ({ s, i })).filter((x) => x.s.tier === k);
    return `<div class="group" data-tier="${k}"><h3 style="--c:${t.color}"><i></i>${t.label} · ${t.desc}（${items.length}）</h3><div class="items">${
      items.map(({ s, i }) => `<button class="item" data-id="${s.id}" style="--c:${t.color}" title="${esc(s.summary)}">${
        s.photo && s.photo.src
          ? `<span class="thumb"><img src="${s.photo.src}" alt="" decoding="async"></span>`
          : '<span class="thumb empty"></span>'
      }<span class="tx"><span class="ln1"><span class="n">${i + 1}</span><span class="nm">${esc(s.name)}</span><b class="tg">${s.tier}</b></span><span class="ln2">${esc(s.city.replace('市', ''))}${s.county ? ' · ' + esc(s.county) : ''}${shortLevel(s.level) ? ' · ' + esc(shortLevel(s.level)) : ''}</span></span></button>`).join('')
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
    const ph = a.photo;
    const prac = a.practical || {};
    const rows = [
      ['门票', prac.ticket], ['预约/购票', prac.booking || a.booking],
      ['开放时间', prac.hours], ['最佳季节', prac.bestSeason || prac.best_time],
      ['交通', prac.transport], ['建议时长', prac.duration]
    ].filter((r) => r[1]);

    detail.innerHTML = `
      <figure class="photo" style="--c:${t.color}">
        <div class="frame">
          ${ph ? '<img id="ph-img" alt="' + esc(a.name) + ' 实景照片">' : '<div class="ph">暂无照片</div>'}
          <span class="tier-flag">${t.label} · ${a.tier} 级</span>
        </div>
        <figcaption>${ph
          ? `📷 ${esc(ph.title || a.name + ' 实景照片')} · ${ph.author ? '作者：' + esc(ph.author) : '作者见来源页'}${ph.license ? ' · 许可：' + (ph.licenseUrl ? '<a href="' + esc(ph.licenseUrl) + '" target="_blank" rel="noopener noreferrer">' + esc(ph.license) + '</a>' : esc(ph.license)) : ' · 许可未确认'}${ph.sourcePage ? ' · <a href="' + esc(ph.sourcePage) + '" target="_blank" rel="noopener noreferrer">来源页</a>' : ''}${ph.visualEvidence ? '<div class="shot-note">画面核验：' + esc(ph.visualEvidence) + '</div>' : ''}`
          : '照片暂缺'}${ph && (ph.usageConfirmed === false || ph.licenseUnconfirmed) ? '<div class="license-warn" role="note" data-testid="license-warn">⚠ ' + esc(ph.licenseWarning || '未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）') + '</div>' : ''}${ph ? '<div class="license-note">核验说明：' + esc(ph.checkedScope || '画面/地点/元数据核验（非商业授权）') + '；checked 仅表示画面、地点与元数据已核对，不等于商业或公开分发授权，许可详情以来源页为准。</div>' : ''}</figcaption>
      </figure>
      <div class="head">
        <h2>${esc(a.name)}</h2>
        <p class="loc">${esc(a.city)}${a.county ? ' · ' + esc(a.county) : ''} · ${a.lat.toFixed(4)}°N, ${a.lng.toFixed(4)}°E</p>
        ${a.objectKind ? `<p class="objkind">代表点类型：<b>${esc(a.objectKind)}</b>（非精确入口或米级导航点）</p>` : ''}
        ${[a.coordSource, a.coordNotes || a.coordAccuracy].filter(Boolean).length ? `<p class="level">定位：${esc([a.coordSource, a.coordNotes || a.coordAccuracy].filter(Boolean).join(' · '))}</p>` : ''}
        ${a.level ? `<p class="level">${esc(a.level)}</p>` : ''}
      </div>
      ${a.summary ? `<p class="summary">${esc(a.summary)}</p>` : ''}
      <div class="sec"><h3>主要看点</h3><ul>${(a.highlights || []).map((h) => `<li>${esc(h)}</li>`).join('')}</ul></div>
      <div class="sec tips"><h3>游玩 Tips</h3><ul>${(a.tips || []).map((h) => `<li>${esc(h)}</li>`).join('')}</ul></div>
      ${rows.length ? `<div class="sec"><h3>实用信息</h3><dl class="prac">${rows.map((r) => `<dt>${r[0]}</dt><dd>${esc(r[1])}</dd>`).join('')}</dl></div>` : ''}
      <div class="sec"><div class="dyn-note">⏱ 动态信息提示：门票、预约、开放时间、交通与最佳季节均为参考口径，可能调整，请以官方当日公告为准。</div></div>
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
    reset() { handlers.onReset(); },
    get panelOpen() { return panelOpen; },
    get currentId() { return currentId; },
    setProgress(p) { progEl.style.width = Math.max(0, Math.min(1, p)) * 100 + '%'; },
    photoState() {
      const img = detail.querySelector('#ph-img');
      const cap = detail.querySelector('figcaption');
      return {
        hasImg: !!img,
        loaded: !!img && img.complete && img.naturalWidth > 0,
        w: img ? img.naturalWidth : 0,
        h: img ? img.naturalHeight : 0,
        id: currentId,
        inline: !!img && /^data:image\/jpeg;base64,/.test(img.getAttribute('src') || ''),
        warn: !!detail.querySelector('.license-warn'),
        caption: cap ? cap.textContent.trim() : ''
      };
    }
  };
}
