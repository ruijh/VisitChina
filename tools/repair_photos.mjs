// 修复损坏的照片候选：原图 URL 在 thumb 主机上会返回 HTML，需改用 upload 主机；并校验图片魔数
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const RAW = path.join(ROOT, 'assets', 'raw');
const UA = 'Anhui3DTravelMap/1.0 (educational demo; local build script)';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function isImage(buf) {
  return (buf.length > 4 && buf[0] === 0xff && buf[1] === 0xd8)
    || (buf.length > 8 && buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47);
}

function urlsFor(u) {
  const clean = u.split('?')[0];
  const hasThumb = clean.includes('/thumb/');
  const upload = clean.replace('https://thumb.wikimedia.org/', 'https://upload.wikimedia.org/');
  const thumb = clean.replace('https://upload.wikimedia.org/', 'https://thumb.wikimedia.org/');
  return hasThumb ? [thumb, upload] : [upload];
}

async function fetchImage(u) {
  for (const url of urlsFor(u)) {
    for (let i = 0; i < 2; i++) {
      try {
        const r = await fetch(url, { headers: { 'User-Agent': UA }, signal: AbortSignal.timeout(40000) });
        if (r.status === 429) { await sleep(4000 * (i + 1)); continue; }
        if (!r.ok) throw new Error('HTTP ' + r.status);
        const buf = Buffer.from(await r.arrayBuffer());
        if (!isImage(buf)) throw new Error('非图片内容');
        return buf;
      } catch (e) { await sleep(1200 * (i + 1)); }
    }
  }
  return null;
}

const files = ['candidates.json'];
for (const f of files) {
  const p = path.join(RAW, f);
  const all = JSON.parse(await fs.readFile(p, 'utf8'));
  let fixed = 0, dropped = 0;
  for (const [id, cands] of Object.entries(all)) {
    const kept = [];
    for (const c of cands) {
      const fp = path.join(RAW, c.file);
      let ok = false;
      try {
        const b = await fs.readFile(fp);
        ok = isImage(b);
      } catch (_) { ok = false; }
      if (!ok) {
        const buf = await fetchImage(c.thumb);
        await sleep(500);
        if (buf) { await fs.writeFile(fp, buf); c.bytes = buf.length; fixed++; ok = true; }
        else { dropped++; }
      }
      if (ok) kept.push(c);
    }
    all[id] = kept;
    if (kept.length !== cands.length) console.log(id, '保留', kept.length, '/', cands.length);
  }
  await fs.writeFile(p, JSON.stringify(all, null, 2), 'utf8');
  console.log(f, '修复', fixed, '丢弃', dropped);
}
