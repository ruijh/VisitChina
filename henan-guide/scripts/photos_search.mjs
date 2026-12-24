import fs from 'node:fs';
import path from 'node:path';
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..');
const OUT = path.join(ROOT, 'photos', 'candidates');
fs.mkdirSync(OUT, { recursive: true });
const UA = 'henan-guide-research/1.0 (independent photo audit; contact: local)';
export const STATIONS = [
  { id: 'longmen-shiku', name: '龙门石窟', city: '洛阳市', queries: ['Longmen Grottoes', '龙门石窟'] },
  { id: 'shaolin-si', name: '少林寺', city: '郑州市', queries: ['Shaolin Monastery', '少林寺'] },
  { id: 'laojunshan', name: '老君山', city: '洛阳市', queries: ['Laojun Mountain Luanchuan', 'Laojunshan', '老君山'] },
  { id: 'yuntaishan', name: '云台山', city: '焦作市', queries: ['Yuntai Mountain Henan', 'Yuntaishan', '云台山'] },
  { id: 'yinxu', name: '殷墟', city: '安阳市', queries: ['Yinxu', '殷墟'] },
  { id: 'baimasi', name: '白马寺', city: '洛阳市', queries: ['White Horse Temple Luoyang', '白马寺'] },
  { id: 'henan-museum', name: '河南博物院', city: '郑州市', queries: ['Henan Museum', '河南博物院'] },
  { id: 'qingming-shangheyuan', name: '清明上河园', city: '开封市', queries: ['Millennium City Park Kaifeng', '清明上河园'] },
  { id: 'kaifengfu', name: '开封府', city: '开封市', queries: ['Kaifeng Fu', '开封府'] },
  { id: 'daxiangguosi', name: '大相国寺', city: '开封市', queries: ['Daxiangguo Temple', '大相国寺'] },
  { id: 'taihang-daxiagu', name: '太行大峡谷', city: '安阳市', queries: ['Taihang Grand Canyon', 'Linzhou Taihang', '太行大峡谷'] },
  { id: 'hongqi-qu', name: '红旗渠', city: '安阳市', queries: ['Red Flag Canal', '红旗渠'] },
  { id: 'longtan-daxiagu', name: '龙潭大峡谷', city: '洛阳市', queries: ['Longtan Grand Canyon', '龙潭大峡谷'] },
  { id: 'yaoshan', name: '尧山', city: '平顶山市', queries: ['Yaoshan Henan', 'Shiren Mountain', '尧山'] },
  { id: 'shennongshan', name: '神农山', city: '焦作市', queries: ['Shennong Mountain', 'Shennong Shan', '神农山'] },
  { id: 'mangdangshan', name: '芒砀山', city: '商丘市', queries: ['Mangdang Mountain', 'Mangdangshan', '芒砀山'] },
  { id: 'chayashan', name: '嵖岈山', city: '驻马店市', queries: ['Chaya Mountain', 'Chayashan', '嵖岈山'] },
  { id: 'jigongshan', name: '鸡公山', city: '信阳市', queries: ['Jigong Mountain', 'Jigongshan', '鸡公山'] },
  { id: 'wangwushan', name: '王屋山', city: '济源市', queries: ['Wangwu Mountain', 'Wangwushan', '王屋山'] },
  { id: 'hangu-guan', name: '函谷关', city: '三门峡市', queries: ['Hangu Pass', 'Hangu Guan', '函谷关'] },
];
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const strip = (s) => String(s || '').replace(/<[^>]*>/g, ' ').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#0?39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/\s+/g, ' ').trim();
async function api(params) {
  const u = 'https://commons.wikimedia.org/w/api.php?' + new URLSearchParams({ format: 'json', formatversion: '2', ...params });
  for (let i = 0; i < 4; i++) {
    try {
      const r = await fetch(u, { headers: { 'User-Agent': UA } });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return await r.json();
    } catch (e) { await sleep(800 * (i + 1)); }
  }
  return null;
}
async function search(q, limit = 14) {
  const j = await api({ action: 'query', generator: 'search', gsrsearch: q + ' filetype:bitmap', gsrnamespace: '6', gsrlimit: String(limit),
    prop: 'imageinfo', iiprop: 'url|size|mime|extmetadata|sha1', iiurlwidth: '1600' });
  const pages = (j && j.query && j.query.pages) || [];
  return pages.map(p => {
    const ii = (p.imageinfo || [])[0] || {}; const em = ii.extmetadata || {};
    return { pageid: p.pageid, title: p.title, index: p.index, width: ii.width, height: ii.height, size: ii.size, mime: ii.mime, url: ii.url, thumburl: ii.thumburl,
      descriptionurl: ii.descriptionurl, sha1: ii.sha1, artist: strip(em.Artist && em.Artist.value), credit: strip(em.Credit && em.Credit.value),
      licenseShort: strip(em.LicenseShortName && em.LicenseShortName.value), licenseUrl: strip(em.LicenseUrl && em.LicenseUrl.value),
      description: strip(em.ImageDescription && em.ImageDescription.value).slice(0, 300), categories: strip(em.Categories && em.Categories.value).slice(0, 260),
      dateTime: strip(em.DateTimeOriginal && em.DateTimeOriginal.value) };
  });
}
const all = {};
for (const s of STATIONS) {
  const byTitle = new Map();
  for (const q of s.queries) {
    const res = await search(q);
    for (const r of res) if (r.pageid && !byTitle.has(r.pageid)) byTitle.set(r.pageid, { ...r, foundBy: q });
    await sleep(250);
  }
  let cands = [...byTitle.values()].filter(r => r.mime === 'image/jpeg' && r.width >= 1000 && r.height >= 600);
  const qwords = s.queries.map(q => q.toLowerCase());
  const score = (r) => {
    const t = r.title.toLowerCase(); let sc = 0;
    for (const q of qwords) { const toks = q.split(/\s+/).filter(x => x.length > 2); if (t.includes(q)) sc += 6; for (const tk of toks) if (t.includes(tk)) sc += 2; }
    if (r.width >= 2400) sc += 2; if (r.width >= 4000) sc += 1;
    if (/map|locator|logo|diagram|plan|chart|seal|icon|flag/i.test(r.title)) sc -= 8;
    return sc;
  };
  cands.sort((a, b) => score(b) - score(a) || b.width - a.width);
  all[s.id] = { id: s.id, name: s.name, city: s.city, queries: s.queries, candidates: cands };
  fs.writeFileSync(path.join(OUT, s.id + '.json'), JSON.stringify(all[s.id], null, 1));
  console.log('== ' + s.id + ' ' + s.name + ' : ' + cands.length + ' candidates');
  cands.slice(0, 8).forEach((c, i) => console.log('  [' + i + '] ' + c.title + ' | ' + c.width + 'x' + c.height + ' | ' + (c.size / 1048576).toFixed(1) + 'MB | ' + c.licenseShort + ' | ' + (c.artist || '').slice(0, 40) + ' | ' + c.description.slice(0, 70)));
}
fs.writeFileSync(path.join(OUT, '_all-summary.json'), JSON.stringify(Object.fromEntries(Object.entries(all).map(([k, v]) => [k, v.candidates.slice(0, 10).map(c => ({ title: c.title, w: c.width, h: c.height, lic: c.licenseShort, artist: c.artist.slice(0, 60), desc: c.description.slice(0, 120), foundBy: c.foundBy }))])), null, 1));
console.log('DONE');
