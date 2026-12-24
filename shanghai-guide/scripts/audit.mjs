// 最终离线一致性检查：24 张实拍、坐标、图钉、导览顺序、引用、HTML 离线依赖
import fs from 'node:fs';
import path from 'node:path';
process.chdir(path.resolve(import.meta.dirname, '..'));
const src = JSON.parse(fs.readFileSync('data/attractions.src.json', 'utf8'));
const cands = JSON.parse(fs.readFileSync('photos/candidates.json', 'utf8'));
const meta = JSON.parse(fs.readFileSync('photos/final.json', 'utf8'));
const report = [];
for (const a of src.attractions) {
  const m = meta[a.id];
  const c = m && cands[a.id] && cands[a.id][m.pick];
  report.push({ id: a.id, tier: a.tier, photo: c ? c.title : null, photo_index: m ? m.pick : null, author: c ? c.author : null, license: c ? c.license : null, source: c ? c.page : null, coord_source: a.coord_source, file: fs.existsSync('photos/final/' + a.id + '.jpg') });
}
const ids = new Set(src.attractions.map((a) => a.id));
const missing = src.tour_order.filter((id) => !ids.has(id));
const html = fs.readFileSync('dist/shanghai-3d-guide.html', 'utf8');
const external = [...html.matchAll(/(?:src|href)=["'](https?:[^"']+)/g)].map((m) => m[1]);
const externalScripts = [...html.matchAll(/<script[^>]+src=/g)].length;
const coords = src.attractions.filter((a) => a.gcj).map((a) => a.id);
const tiers = src.attractions.reduce((acc, a) => { acc[a.tier] = (acc[a.tier] || 0) + 1; return acc; }, {});
const bytes = fs.statSync('dist/shanghai-3d-guide.html').size;
const root = '上海3D旅行导览地图.html';
const rootOk = fs.existsSync(root) && fs.readFileSync(root, 'utf8') === html;
fs.writeFileSync('data/final-audit.json', JSON.stringify({ attractions: report, tour_missing: missing, tiers, external_resources: external, external_script_tags: externalScripts, approx_gcj_coords: coords, html_bytes: bytes, root_copy_matches: rootOk }, null, 1));
console.log(JSON.stringify({ tour_missing: missing, tiers, external_resources: external, external_script_tags: externalScripts, approx_gcj_coords: coords, html_mb: (bytes / 1048576).toFixed(2), root_copy_matches: rootOk, photos: report.filter((r) => r.file).length }, null, 2));
for (const r of report) console.log(r.id + ' L' + r.tier + ' [' + r.photo_index + '] ' + r.photo + ' | ' + r.author + ' | ' + r.license + ' | ' + r.coord_source);