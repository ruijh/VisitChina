// 合并景点基础数据（层级/坐标/视角）与核实资料，输出 src/data/attractions.js
import fs from 'node:fs';
import { wgs84ToGcj02, project } from './geo.mjs';
import path from 'node:path';
process.chdir(path.resolve(import.meta.dirname, '..'));
const src = JSON.parse(fs.readFileSync('data/attractions.src.json', 'utf8'));
const facts = {};
for (const f of ['research/facts_a.json', 'research/facts_b.json']) {
  if (!fs.existsSync(f)) { console.log('缺少', f); continue; }
  for (const it of JSON.parse(fs.readFileSync(f, 'utf8')).items) facts[it.id] = it;
}
const out = src.attractions.map((s) => {
  const f = facts[s.id];
  if (!f) throw new Error('缺少核实资料: ' + s.id);
  const [lat, lng] = s.wgs ? wgs84ToGcj02(s.wgs[0], s.wgs[1]) : s.gcj;
  const [x, z] = project(lat, lng);
  return {
    id: s.id, name: f.name_zh, name_en: f.name_en, district: f.district, tier: s.tier,
    lat: +lat.toFixed(5), lng: +lng.toFixed(5), x: +x.toFixed(3), z: +z.toFixed(3), coord_source: s.coord_source,
    summary: f.summary, highlights: f.highlights, tips: f.tips,
    ticket: f.ticket, booking: f.booking, hours: f.hours, metro: f.metro, duration: f.duration, best_time: f.best_time,
    sources: f.sources || [], notes: f.notes || '', info_date: '2026-12',
    view: s.view || null, landmark: s.landmark || null
  };
});
fs.mkdirSync('src/data', { recursive: true });
fs.writeFileSync('src/data/attractions.js', '// 自动生成：scripts/build-data.mjs\nexport const ATTRACTIONS = ' + JSON.stringify(out) + ';\nexport const TOUR_ORDER = ' + JSON.stringify(src.tour_order) + ';\n');
console.log('attractions', out.length, 'tour', src.tour_order.length, 'bytes', fs.statSync('src/data/attractions.js').size);
for (const a of out) console.log(a.id.padEnd(24), 'L' + a.tier, a.lat.toFixed(4), a.lng.toFixed(4), 'x=' + a.x.toFixed(2), 'z=' + a.z.toFixed(2), a.name);