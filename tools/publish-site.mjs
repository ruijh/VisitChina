import { readFile, writeFile, copyFile } from 'node:fs/promises';
import path from 'node:path';
import { root, out, regions, dir, verifyGuide } from './guides.mjs';

const site = path.join(root, 'site');
const template = await readFile(path.join(site, 'index.html'), 'utf8');
const credits = JSON.parse(await readFile(path.join(out, 'photo-credits.json'), 'utf8'));
const esc = text => String(text).replace(/[&<>"']/g, c => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
})[c]);

const byName = new Map(credits.map(c => [c.province, c]));
const hero = byName.get('安徽');
const published = regions.map(r => r.id);
if (new Set(published).size !== 34 || published.length !== 34) throw Error('Expected 34 guides');
for (const r of regions) {
  await verifyGuide(r);
  if (byName.get(r.name)?.cover !== '/images/' + r.id + '.webp') throw Error('Missing cover: ' + r.id);
}

function card(r) {
  return `<article class="province is-published" id="${r.id}" data-region="${r.region}" data-name="${r.name}">
<a class="province-body" href="guide/${r.id}/"><span class="province-rank">${r.short}</span>
<div class="province-content"><div class="province-picture"><img src=".${byName.get(r.name).cover}" alt="${r.name}目的地实景" width="1100" height="611" loading="lazy"><span class="province-pin">◉</span></div>
<div class="province-meta">${r.region} / ${r.stations} 个景点</div>
<div class="province-id"><h3>${r.name}</h3><span class="province-latin">${r.latin}</span><span class="condition">VIEW →</span></div>
<p>${esc(r.description)}</p><div class="province-foot">${esc(r.picks)}</div><span class="enter">探索导览 ↗</span></div></a></article>`;
}

// Schematic grid keeps adjacent municipalities and coastal regions individually clickable.
const layout = [
  '..........黑', '.新....蒙..吉.', '...甘宁.晋京.辽.', '..青..陕.冀津..',
  '.藏.川..豫.鲁..', '....渝.鄂皖苏沪.', '..滇.黔湘赣.浙..', '....桂粤.闽.台.', '....琼澳港....'
];
function point(r) {
  const row = layout.findIndex(line => line.includes(r.short));
  if (row < 0) throw Error('Missing map point: ' + r.name);
  const col = layout[row].indexOf(r.short);
  return `<a class="atlas-dot" href="guide/${r.id}/" aria-label="${r.name}" title="${r.name}" style="grid-area:${row+1}/${col+1}">${r.short}<span>${r.name}</span></a>`;
}

function credit(c) {
  const terms = c.licenseUrl ? ` · <a href="${esc(c.licenseUrl)}" target="_blank" rel="noopener noreferrer">许可</a>` : '';
  return `<div class="photo-credit"><strong>${c.province}</strong><a href="${esc(c.page)}" target="_blank" rel="noopener noreferrer">${esc(c.title || '原始照片')}</a><br>摄影：${esc(c.artist)} · ${esc(c.license)}${terms}<br><small>首页外观调整：裁剪 / WebP 压缩。</small></div>`;
}

const index = template.replace('<!--REGIONS-->', regions.map(card).join('\n'))
  .replace('<!--MAP_POINTS-->', regions.map(point).join('\n'))
  .replace('<!--CREDITS-->', credits.map(credit).join('\n'))
  .replaceAll('{{PUBLISHED_COUNT}}', String(regions.length))
  .replaceAll('{{TOTAL_COUNT}}', String(regions.length))
  .replaceAll('{{STATIONS}}', String(regions.reduce((sum, r) => sum + r.stations, 0)))
  .replaceAll('{{HERO_IMAGE}}', hero.cover)
  .replaceAll('{{HERO_TITLE}}', esc(hero.title.replace(/^File:/, '')))
  .replaceAll('{{HERO_ARTIST}}', esc(hero.artist))
  .replaceAll('{{HERO_LICENSE}}', esc(hero.license))
  .replaceAll('{{HERO_PAGE}}', esc(hero.page));

const shell = await readFile(path.join(site, 'guide.html'), 'utf8');
for (const r of regions) {
  const options = regions.map(o => `<option value="${o.id}"${r === o ? ' selected' : ''}>${o.name} · ${o.stations} 站</option>`);
  await writeFile(path.join(dir(r.id), 'index.html'), shell.replaceAll('{{NAME}}', r.name)
    .replaceAll('{{ID}}', r.id).replace('<!--OPTIONS-->', options.join('')));
}

for (const file of ['style.css','app.js','favicon.svg','guide-shell.js','guide-shell.css']) {
  await copyFile(path.join(site, file), path.join(out, file === 'guide-shell.css' ? 'vc-guide.css' : file));
}
await copyFile(path.join(root, 'LICENSE'), path.join(out, 'LICENSE.txt'));
await writeFile(path.join(out, 'index.html'), index);
await writeFile(path.join(out, '.nojekyll'), '');
await writeFile(path.join(out, 'deployment-manifest.json'), JSON.stringify({published, pending: []}, null, 2) + '\n');
console.log('Published', published.length, 'guides with', credits.length, 'cover credits.');
