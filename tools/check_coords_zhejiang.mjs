// 核实景点坐标：Wikidata 实体搜索 + P625 坐标 + 行政区归属，输出紧凑对照表
// 用法：node tools/check_coords.mjs
import fs from 'node:fs/promises';
import path from 'node:path';
import { ATTRACTIONS } from './attractions_zhejiang.mjs';

import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const UA = 'Zhejiang3DTravelMap/1.0 (educational demo)';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function api(url, tries = 5) {
  for (let i = 0; i < tries; i++) {
    try {
      const r = await fetch(url, { headers: { 'User-Agent': UA } });
      if (r.status === 429) { await sleep(5000 * (i + 1)); continue; }
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const j = await r.json();
      if (j?.error?.code === 'cirrussearch-too-busy-error') { await sleep(6000 * (i + 1)); continue; }
      return j;
    } catch (e) { if (i === tries - 1) throw e; await sleep(2500 * (i + 1)); }
  }
}

const rows = [];
for (const a of ATTRACTIONS) {
  const terms = [a.name, ...a.kw.filter((k) => /^[A-Za-z' ]+$/.test(k))].slice(0, 3);
  const found = [];
  for (const t of terms) {
    try {
      const j = await api('https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&limit=4&language=zh&search=' + encodeURIComponent(t));
      for (const s of j.search || []) found.push({ id: s.id, label: s.label, desc: (s.description || '').slice(0, 40) });
    } catch (e) { /* ignore */ }
    await sleep(500);
  }
  const uniq = [...new Map(found.map((f) => [f.id, f])).values()].slice(0, 4);
  for (const u of uniq) {
    try {
      const j = await api('https://www.wikidata.org/w/api.php?action=wbgetclaims&format=json&entity=' + u.id + '&property=P625');
      const c = j?.claims?.P625?.[0]?.mainsnak?.datavalue?.value;
      if (c) u.coord = [+(c.latitude).toFixed(4), +(c.longitude).toFixed(4)];
    } catch (e) { /* ignore */ }
    await sleep(400);
  }
  const line = `${a.id.padEnd(18)} 预估 ${a.lat.toFixed(4)},${a.lng.toFixed(4)} | ` +
    uniq.map((u) => `${u.id} ${u.label}${u.desc ? '(' + u.desc + ')' : ''}${u.coord ? ' @' + u.coord.join(',') : ''}`).join(' ; ');
  rows.push(line);
  console.log(line);
  fs.writeFileSync(path.join(ROOT, 'zhejiang-map', 'data', 'wikidata_coords.partial.txt'), rows.join('
') + '
', 'utf8');
}
await fs.writeFile(path.join(ROOT, 'zhejiang-map', 'data', 'wikidata_coords.txt'), rows.join('\n') + '\n', 'utf8');
console.log('完成');
