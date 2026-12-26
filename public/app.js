(() => {
  const search = document.querySelector('#province-search');
  const cards = [...document.querySelectorAll('.province')];
  const total = document.querySelector('.total');
  const svg = document.querySelector('.china-map');
  const areas = new Map([...svg.querySelectorAll('.atlas-region')].map(a => [a.dataset.guide,a]));
  let region = '全部';

  function filter() {
    const terms = search.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    let count = 0;
    for (const card of cards) {
      const text = (card.dataset.name+' '+card.dataset.region+' '+card.textContent).toLowerCase();
      card.hidden = (region !== '全部' && region !== card.dataset.region) || !terms.every(t => text.includes(t));
      areas.get(card.id).classList.toggle('muted',card.hidden);
      if (!card.hidden) count++;
    }
    total.textContent = count + ' 个目的地';
    document.querySelector('#no-results').hidden = count > 0;
  }
  const filters = document.querySelectorAll('.filter');
  filters.forEach(button => button.addEventListener('click', () => {
    region = button.dataset.region;
    filters.forEach(item => item.setAttribute('aria-pressed',String(item === button)));
    filter();
  }));
  search.addEventListener('input',filter);
  window.addEventListener('pageshow',filter);

  const {x,y,width,height} = svg.viewBox.baseVal;
  const center = {x:x+width/2, y:y+height/2};
  const zooms = [1,1.5,2,3,4];
  const tools = document.querySelector('.atlas-tools');
  let level = 0;
  let cx = center.x, cy = center.y;
  const clamp = (v,min,max) => Math.max(min,Math.min(v,max));

  function redraw() {
    const factor = zooms[level], w = width/factor, h = height/factor;
    cx = clamp(cx,x+w/2,x+width-w/2);
    cy = clamp(cy,y+h/2,y+height-h/2);
    svg.setAttribute('viewBox',[cx-w/2,cy-h/2,w,h].join(' '));
    svg.classList.toggle('enlarged',level>0);
    tools.querySelector('output').value = factor*100+'%';
    tools.querySelector('[data-zoom="in"]').disabled = level === zooms.length-1;
    tools.querySelector('[data-zoom="out"]').disabled = level === 0;
    tools.querySelector('[data-zoom="reset"]').disabled = level === 0;
  }
  tools.addEventListener('click', e => {
    const action = e.target.dataset.zoom;
    if (!action) return;
    level = action === 'reset' ? 0 : clamp(level+(action === 'in' ? 1 : -1),0,zooms.length-1);
    redraw();
  });

  // Do not capture ordinary taps. Only suppress navigation after an actual pan.
  let drag, moved = false;
  svg.addEventListener('pointerdown', e => {
    if (!e.isPrimary || e.button !== 0) return;
    moved = false;
    if (level) drag = {id:e.pointerId,x:e.clientX,y:e.clientY,cx,cy,unit:width/zooms[level]/svg.clientWidth};
  });
  svg.addEventListener('dragstart',e => e.preventDefault());
  svg.addEventListener('pointermove', e => {
    if (drag?.id !== e.pointerId) return;
    const dx = e.clientX-drag.x, dy = e.clientY-drag.y;
    if (!moved && Math.hypot(dx,dy) < 6) return;
    if (!moved) {
      svg.setPointerCapture(e.pointerId);
      svg.classList.add('dragging');
      moved = true;
    }
    cx = drag.cx - dx*drag.unit;
    cy = drag.cy - dy*drag.unit;
    redraw();
  });
  function endDrag(e) {
    if (drag?.id === e.pointerId) {
      drag = null;
      svg.classList.remove('dragging');
    }
  }
  window.addEventListener('pointerup',endDrag);
  window.addEventListener('pointercancel',endDrag);
  svg.addEventListener('click',e => {
    if (moved && e.detail !== 0) e.preventDefault();
    moved = false;
  },true);
  svg.addEventListener('focusin',e => {
    const link = e.target.closest('.atlas-region');
    if (!level || !link?.matches(':focus-visible')) return;
    const label = link.querySelector('.map-label').transform.baseVal.getItem(0).matrix;
    cx = label.e;
    cy = label.f;
    redraw();
  });
})();