import { readFile } from 'node:fs/promises';
import { regions } from './guides.mjs';

const geo = JSON.parse(await readFile(new URL('../site/atlas-geometry.json', import.meta.url), 'utf8'));

// Label positions in the Albers projection. Leader lines start inside small regions.
const labels = {
  新疆:[197,271], 西藏:[213,509], 青海:[377,429],
  内蒙古:[582,299], 甘肃:[398,321], 黑龙江:[891,103], 吉林:[889,208], 辽宁:[844,275],
  四川:[476,554], 云南:[469,689], 广西:[620,717], 贵州:[575,642],
  湖南:[677,618], 湖北:[681,540], 江西:[754,614], 广东:[714,703],
  河南:[706,466], 山东:[783,404], 陕西:[609,452], 重庆:[599,567],
  宁夏:[561,395], 山西:[665,396], 河北:[718,361], 安徽:[775,514],
  福建:[812,642], 江苏:[829,470], 浙江:[849,567],
  北京:[661,258, 'M741 321L712 258H691'],
  天津:[834,347, 'M760 341L786 347H804'],
  上海:[944,499, 'M862 518L895 499H914'],
  海南:[558,819, 'M648 818L610 819H588'],
  台湾:[896,811, 'M880 688L871 741L892 788'],
  香港:[821,760, 'M740 738L780 760H791'],
  澳门:[759,829, 'M728 744L721 801L733 815']
};
function area(name) {
  const r = regions.find(region => region.name === name);
  const [x,y,leader] = labels[name];
  const [px,py] = leader ? leader.slice(1).split('L')[0].split(' ') : [x,y];
  const width = name.length === 3 ? 86 : 52;
  const small = ['宁夏','山西','河北','陕西','安徽','重庆','江苏','江西','福建'].includes(name);
  return `<a class="atlas-region${leader ? ' callout' : ''}" href="guide/${r.id}/" data-guide="${r.id}" aria-label="${name}三维旅行地图">
    <path class="land" d="${geo.routes[r.id]}"/>
${leader ? `    <path class="leader" d="${leader}"/><circle class="pin" cx="${px}" cy="${py}" r="4.3"/>\n` : ''}    <g class="map-label" transform="translate(${x} ${y})">
      <rect x="${-width/2}" y="-17" width="${width}" height="34" rx="4"/>
      <text y="1"${small ? ' class="compact-name"' : ''}>${name}</text>
    </g>
  </a>`;
}

export function atlas() {
  return `<section class="atlas" id="atlas" aria-labelledby="atlas-title">
  <div class="atlas-intro">
    <h3 id="atlas-title">顺山河而行。</h3>
    <p>点击省区或地名，打开三维旅行地图。</p>
    <div class="atlas-tools" role="group" aria-label="中国地图缩放">
      <button type="button" data-zoom="out" title="缩小" aria-label="缩小地图" disabled>−</button>
      <output aria-label="地图缩放比例">100%</output>
      <button type="button" data-zoom="in" title="放大" aria-label="放大地图">+</button>
      <button type="button" data-zoom="reset" aria-label="恢复全国视图" disabled>复位</button>
    </div>
  </div>
  <div class="atlas-viewport">
    <svg class="china-map" viewBox="-24 -22 1128 904" role="group" aria-label="中国地图，34 个可进入的省级地区" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <pattern id="relief" x="-10" y="-10" width="1020" height="860" patternUnits="userSpaceOnUse" viewBox="0 0 1020 860">
          <image href="images/atlas-relief.webp" width="1020" height="860"/>
        </pattern>
      </defs>
      <path class="maritime" d="${geo.sea}"/>
      ${Object.keys(labels).map(area).join('\n      ')}
      <g class="islands" aria-label="南海诸岛附图">
        <rect x="945" y="622" width="140" height="236" rx="3"/>
        <path d="${geo.islands}"/>
        <path class="maritime" d="${geo.maritime}"/>
        <text x="1015" y="845" text-anchor="middle">南海诸岛</text>
      </g>
    </svg>
  </div>
  <div class="atlas-key">
    <span class="elevation">低海拔<span></span>高海拔</span>
    <p>旅行导览示意图 · <a href="https://datav.aliyun.com/portal/school/atlas/area_selector" rel="noopener" target="_blank">DataV</a> · <a href="https://registry.opendata.aws/terrain-tiles/" rel="noopener" target="_blank">Mapzen</a></p>
  </div>
</section>`;
}