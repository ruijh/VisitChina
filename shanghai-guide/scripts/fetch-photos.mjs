// 为每个景点从 Wikimedia Commons 检索真实照片候选并下载缩略图
import fs from 'node:fs';
import path from 'node:path';
const UA = 'Shanghai3DGuide/1.0 (local educational map project; contact: local-user)';
const API = 'https://commons.wikimedia.org/w/api.php';
const DIR = path.resolve('photos/candidates');
fs.mkdirSync(DIR, { recursive: true });
const list = [
  ['bund', ['The Bund Shanghai', '外滩 上海']],
  ['oriental_pearl', ['Oriental Pearl Tower', '东方明珠']],
  ['shanghai_tower', ['Shanghai Tower', '上海中心大厦']],
  ['yu_garden', ['Yu Garden Shanghai', '豫园']],
  ['disneyland', ['Shanghai Disneyland', '上海迪士尼乐园']],
  ['nanjing_road', ['Nanjing Road Shanghai', '南京路步行街']],
  ['jingan_temple', ["Jing'an Temple", '静安寺']],
  ['shanghai_museum', ['Shanghai Museum', '上海博物馆']],
  ['xintiandi', ['Xintiandi Shanghai', '新天地 上海']],
  ['tianzifang', ['Tianzifang', '田子坊']],
  ['wukang_mansion', ['Wukang Mansion', '武康大楼']],
  ['science_museum', ['Shanghai Science and Technology Museum', '上海科技馆']],
  ['china_art_museum', ['China Art Museum', '中华艺术宫', 'China Pavilion Expo 2010']],
  ['natural_history_museum', ['Shanghai Natural History Museum', '上海自然博物馆']],
  ['ocean_aquarium', ['Shanghai Ocean Aquarium', '上海海洋水族馆']],
  ['xujiahui_cathedral', ['St. Ignatius Cathedral Shanghai', 'Xujiahui Cathedral', '徐家汇天主堂']],
  ['swfc', ['Shanghai World Financial Center', '上海环球金融中心']],
  ['waibaidu_bridge', ['Waibaidu Bridge', '外白渡桥']],
  ['s1933', ['1933 Shanghai', '1933老场坊']],
  ['m50', ['M50 Shanghai art district', 'M50 创意园', 'Moganshan Road 50']],
  ['zhujiajiao', ['Zhujiajiao', '朱家角']],
  ['sheshan', ['Sheshan', '佘山', 'Sheshan Basilica']],
  ['qibao', ['Qibao Shanghai', '七宝老街']],
  ['wild_animal_park', ['Shanghai Wild Animal Park', '上海野生动物园']]
];
const BAD = /map|地图|logo|plan|diagram|stamp|ticket|poster|flag|coat|seal|svg|chart|sign|metro|station|railway|airport|hotel|restaurant|menu|banner|icon|portrait|people|selfie/i;
const strip = (s) => (s || '').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const out = {};
const only = process.argv.slice(2);
for (const [id, queries] of list) {
  if (only.length && !only.includes(id)) continue;
  const seen = new Set();
  const cands = [];
  for (const q of queries) {
    const url = API + '?action=query&format=json&generator=search&gsrsearch=' + encodeURIComponent(q) + '&gsrnamespace=6&gsrlimit=10&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=640';
    let pages = [];
    for (let a = 0; a < 3 && !pages.length; a++) {
      try {
        const res = await fetch(url, { headers: { 'User-Agent': UA } });
        const j = await res.json();
        pages = Object.values(j.query?.pages || {});
      } catch (e) { await sleep(1500); }
    }
    for (const p of pages) {
      const ii = p.imageinfo && p.imageinfo[0];
      if (!ii || !/^image\/(jpeg|png)$/.test(ii.mime)) continue;
      if (ii.width < 900 || ii.height < 500) continue;
      if (ii.width / ii.height < 0.8 || ii.width / ii.height > 2.6) continue;
      const title = p.title.replace(/^File:/, '');
      if (BAD.test(title)) continue;
      if (seen.has(title)) continue;
      seen.add(title);
      const em = ii.extmetadata || {};
      cands.push({ title, query: q, rank: p.index || 99, w: ii.width, h: ii.height, thumb: ii.thumburl, page: ii.descriptionurl, license: strip(em.LicenseShortName?.value), author: strip(em.Artist?.value).slice(0, 80), credit: strip(em.Credit?.value).slice(0, 80), desc: strip(em.ImageDescription?.value).slice(0, 140) });
    }
    await sleep(300);
  }
  cands.sort((a, b) => a.rank - b.rank);
  const picked = cands.slice(0, 4);
  for (let i = 0; i < picked.length; i++) {
    const c = picked[i];
    const file = path.join(DIR, id + '_' + i + '.jpg');
    if (!fs.existsSync(file)) {
      try {
        const res = await fetch(c.thumb, { headers: { 'User-Agent': UA } });
        if (!res.ok) throw new Error('http ' + res.status);
        fs.writeFileSync(file, Buffer.from(await res.arrayBuffer()));
      } catch (e) { c.err = e.message; }
    }
    c.file = path.basename(file);
  }
  out[id] = picked;
  console.log('# ' + id + ' cands=' + cands.length);
  picked.forEach((c, i) => console.log('  [' + i + '] ' + c.title.slice(0, 70) + ' | ' + c.license + ' | ' + c.author.slice(0, 30) + (c.err ? ' | ERR ' + c.err : '')));
}
const outFile = path.resolve('photos/candidates.json');
let prev = {};
try { prev = JSON.parse(fs.readFileSync(outFile, 'utf8')); } catch (e) {}
fs.writeFileSync(outFile, JSON.stringify({ ...prev, ...out }, null, 1));
console.log('saved', outFile);