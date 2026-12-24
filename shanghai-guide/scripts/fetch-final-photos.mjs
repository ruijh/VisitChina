// 按 data/photo-picks.json 下载最终选用照片的 1280px 版本，并记录来源信息
import fs from 'node:fs';
import path from 'node:path';
const UA = { 'User-Agent': 'Shanghai3DGuide/1.0 (offline travel map project) Node.js/24' };
const cands = JSON.parse(fs.readFileSync('photos/candidates.json', 'utf8'));
const picks = JSON.parse(fs.readFileSync('data/photo-picks.json', 'utf8'));
const dir = path.resolve('photos/final');
fs.mkdirSync(dir, { recursive: true });
const metaFile = path.resolve('photos/final.json');
const meta = fs.existsSync(metaFile) ? JSON.parse(fs.readFileSync(metaFile, 'utf8')) : {};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
for (const [id, pick] of Object.entries(picks)) {
  const c = cands[id] && cands[id][pick.index];
  if (!c) { console.log('MISSING candidate', id, pick.index); continue; }
  const file = path.join(dir, id + '.jpg');
  meta[id] = { title: c.title, author: c.author, license: c.license, licenseUrl: c.licenseUrl, page: c.page, desc: c.desc, pick: pick.index, focus: pick.focus || null, url: c.thumb };
  if (fs.existsSync(file) && fs.statSync(file).size > 20000) continue;
  const url = c.thumb.replace('thumb.wikimedia.org', 'upload.wikimedia.org').replace('/500px-', '/1280px-');
  let ok = false;
  for (let a = 0; a < 5 && !ok; a++) {
    try {
      const r = await fetch(url, { headers: UA, signal: AbortSignal.timeout(40000) });
      if (r.status === 429) throw new Error('429');
      if (!r.ok) throw new Error('http ' + r.status);
      const b = Buffer.from(await r.arrayBuffer());
      if (b.length < 20000) throw new Error('too small');
      fs.writeFileSync(file, b);
      ok = true;
      console.log('ok', id, b.length);
    } catch (e) { console.log('retry', id, e.message); await sleep(e.message === '429' ? 25000 : 4000); }
  }
  if (!ok) console.log('FAILED', id);
  await sleep(1500);
}
fs.writeFileSync(metaFile, JSON.stringify(meta, null, 1));
console.log('final meta', Object.keys(meta).length);