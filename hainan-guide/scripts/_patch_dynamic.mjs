import fs from 'node:fs';
const fp = 'E:/3D地图/hainan-guide/data/attractions.json';
const doc = JSON.parse(fs.readFileSync(fp, 'utf8'));
let changed = 0;
for (const s of doc.stations) {
  for (const k of ['ticket', 'booking', 'hours', 'bestSeason']) {
    const t = s.practical[k] || '';
    if (!(/官方/.test(t) && /公告/.test(t))) {
      if (/以现场当日公告为准/.test(t)) s.practical[k] = t.replace('以现场当日公告为准', '以现场及官方当日公告为准');
      else if (/以官方当日公告为准/.test(t) && !/官方/.test(t)) s.practical[k] = t.replace('以官方当日公告为准', '以官方当日公告为准');
      else s.practical[k] = t.replace(/。?$/, '；具体以官方当日公告为准。');
      changed++;
      console.log('patched', s.id, k, '=>', s.practical[k].slice(0, 70));
    }
  }
  s.booking = s.practical.booking;
}
fs.writeFileSync(fp, JSON.stringify(doc, null, 1), 'utf8');
console.log('changed', changed);
for (const s of doc.stations) { const bad = ['ticket', 'booking', 'hours', 'bestSeason'].filter((k) => !(/官方/.test(s.practical[k] || '') && /公告/.test(s.practical[k] || ''))); if (bad.length || s.booking !== s.practical.booking) console.log('STILL BAD', s.id, bad); }
