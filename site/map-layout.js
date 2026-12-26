// Keep the map engines in charge of projection. Only resolve screen-space conflicts.
(() => {
  const layerSelector = '#labels:not(button),#names,.map-overlay,.geo-points';
  const pin = '.plabel,.pin-label,.lbl-station,.map-station-button,.map-tag';
  const label = pin + ',.place,.place-label,.dlabel,.lbl';
  const selected = '.active,.is-active,.is-on,.selected,.current,:focus-visible';
  const protectedAreas = [
    '#brand','#hero','#legend','#topbar','#tourbar','#tourcard','#map-options','#map-sources','#sources',
    '#atlas-theme-open','#tools > button','#tools .chips','#layers','#page-notice','#btn-expand',
    '#directory','#panel','#sidebar','#drawer','#details','#detail:not(#drawer #detail)',
    '#sb-toggle','#plaque','#station-list','#reopen','#hint','#toast','.zoom','.tour','.map-control','.credit',
    '.topbar','.toolbar','.tools','.legend','.left','.side','.bottom-command','.map-tools',
    '.map-label','.mode-switch','.detail-panel','.left-panel','#layerPop','#credits','body > header','body > footer'
  ].join(',');
  const overlap = (a,b) => a.left < b.right+4 && a.right > b.left-4 &&
    a.top < b.bottom+4 && a.bottom > b.top-4;
  const rank = el => el.matches(selected) ? 0 : el.matches(pin) ? 1 :
    el.matches('.city,.prefect,.dlabel') ? 2 : 3;
  const layers = new Set();
  function obstacles() {
    const occupied = [];
    for (const el of document.querySelectorAll(protectedAreas)) {
      if (el.closest('[hidden],details:not([open]) > :not(summary)')) continue;
      const box = el.getBoundingClientRect();
      if (!box.width || !box.height || box.right <= 0 || box.bottom <= 0 ||
          box.left >= innerWidth || box.top >= innerHeight) continue;
      const style = getComputedStyle(el);
      if (style.visibility === 'hidden' || Number(style.opacity) < .1) continue;
      occupied.push(box);
    }
    return occupied;
  }
  let dirty = false;
  function place() {
    dirty = false;
    const occupied = obstacles();
    const candidates = [];
    const suppress = new Set();
    const restore = new Set();
    const visiblePins = new Set();
    for (const layer of layers) {
      const bounds = layer.getBoundingClientRect();
      if (!bounds.width || !bounds.height) continue;
      for (const el of layer.querySelectorAll(label)) {
        const covered = el.hasAttribute('data-vc-covered');
        if (covered) restore.add(el);
        if (el.hidden || el.matches('.hide,.crowded-label,.map-label-occluded')) continue;
        const box = el.getBoundingClientRect();
        if (!box.width || !box.height) continue;
        const style = getComputedStyle(el);
        if ((!covered && style.visibility === 'hidden') || Number(style.opacity) < .01) continue;
        const clip = box.left < Math.max(2,bounds.left) || box.top < Math.max(2,bounds.top) ||
          box.right > Math.min(innerWidth-2,bounds.right) || box.bottom > Math.min(innerHeight-2,bounds.bottom);
        if (clip) suppress.add(el);
        else candidates.push({el,box,priority:rank(el)});
      }
    }
    for (const {el,box} of candidates.sort((a,b) => a.priority-b.priority)) {
      if (occupied.some(r => overlap(box,r))) suppress.add(el);
      else {
        occupied.push(box);
        if (el.matches('.plabel')) visiblePins.add(el);
      }
    }
    // Visibility preserves the measured width and the original positions for the next pass.
    for (const el of restore) if (!suppress.has(el)) el.removeAttribute('data-vc-covered');
    for (const el of suppress) if (!restore.has(el)) el.setAttribute('data-vc-covered','');
    // The SVG paths and their endpoint circles follow the station buttons in data order.
    const pins = document.querySelectorAll('#labels .plabel');
    if (pins.length) {
      for (const selector of ['.leaders .leader','.leaders .leader-dot']) {
        const lines = document.querySelectorAll(selector);
        if (lines.length === pins.length) {
          lines.forEach((line,i) => line.toggleAttribute('data-vc-covered', !visiblePins.has(pins[i])));
        }
      }
    }
  }
  function schedule() {
    if (dirty || document.hidden) return;
    dirty = true;
    requestAnimationFrame(place);
  }
  function settled() {
    schedule();
    clearTimeout(settled.timer);
    settled.timer = setTimeout(schedule,350);
  }
  // Apply the new projection before paint, in the same frame as the camera update.
  const changes = new MutationObserver(records => {
    if (!document.hidden && records.some(m => m.type === 'childList' ||
        m.oldValue !== m.target.getAttribute(m.attributeName))) place();
  });
  const sizes = new ResizeObserver(place);
  function connect() {
    for (const layer of document.querySelectorAll(layerSelector)) {
      if (layers.has(layer)) continue;
      layers.add(layer);
      changes.observe(layer,{subtree:true,childList:true,attributes:true,attributeOldValue:true,
        attributeFilter:['style','class','hidden']});
      sizes.observe(layer);
    }
    document.querySelectorAll(protectedAreas).forEach(el => sizes.observe(el));
    settled();
  }
  // Shaanxi also draws city and summit labels as camera-facing Three.js sprites.
  // Project the full sprite dimensions, including perspective, before each render.
  function installSpriteLayout() {
    const scene = window.__shaanxiMap?.scene;
    if (!scene) return;
    const render = scene.onBeforeRender;
    const labels = [];
    scene.traverse(node => {
      if (node.isSprite && node.renderOrder === 8) labels.push(node);
    });
    scene.onBeforeRender = function(renderer,world,camera,...args) {
      render.call(this,renderer,world,camera,...args);
      if (!labels.some(el => el.parent.visible)) return;
      const used = obstacles();
      document.querySelectorAll('.geo-points .map-tag:not([hidden])').forEach(el => {
        if (getComputedStyle(el).visibility === 'visible') used.push(el.getBoundingClientRect());
      });
      const projection = camera.projectionMatrix.elements;
      for (const el of labels) {
        if (!el.parent.visible) continue;
        const pos = el.position.clone().setFromMatrixPosition(el.matrixWorld).applyMatrix4(camera.matrixWorldInverse);
        const depth = -pos.z;
        const w = el.scale.x * projection[0] * innerWidth / (4*depth);
        const h = el.scale.y * projection[5] * innerHeight / (4*depth);
        pos.applyMatrix4(camera.projectionMatrix);
        const x = (1+pos.x)*innerWidth/2, y = (1-pos.y)*innerHeight/2;
        const box = {left:x-w, right:x+w, top:y-h, bottom:y+h};
        el.visible = depth > 0 && box.left >= 4 && box.top >= 4 &&
          box.right < innerWidth-4 && box.bottom < innerHeight-4 &&
          !used.some(other => overlap(box,other));
        if (el.visible) used.push(box);
      }
    };
  }
  if (document.documentElement.dataset.mapsRegion === 'shaanxi') {
    Promise.resolve(window.__travelBootPromise).then(() => {
      installSpriteLayout();
      connect();
    });
  }
  connect();
  window.addEventListener('load',connect,{once:true});
  window.addEventListener('resize',settled);
  window.addEventListener('atlas-style',settled);
  document.addEventListener('click',settled,true);
  document.addEventListener('transitionend',schedule,true);
  document.addEventListener('visibilitychange',schedule);
  document.fonts.ready.then(settled);
})();
