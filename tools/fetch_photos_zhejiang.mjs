// 抓取每个景点的真实照片候选（Wikimedia Commons 文件搜索，本机 *.wikipedia.org 不可达）
// 用法：node tools/fetch_photos.mjs [--only=id1,id2] [--force]
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ATTRACTIONS } from './attractions_zhejiang.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const RAW = path.join(ROOT, 'assets', 'zhejiang', 'raw');
const UA = 'Zhejiang3DTravelMap/1.0 (educational demo; local build script)';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const onlyArg = process.argv.find((a) => a.startsWith('--only='));
const ONLY = onlyArg ? onlyArg.slice(7).split(',').filter(Boolean) : null;
const FORCE = process.argv.includes('--force');

function stripHtml(s) {
  if (!s) return '';
  return String(s).replace(/<[^>]*>/g, '').replace(/&amp;/g, '&').replace(/&quot;/g, '"')
    .replace(/&#0?39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/\s+/g, ' ').trim();
}

async function api(url, tries = 3) {
  let lastErr;
  for (let i = 0; i < tries; i++) {
    try {
      const r = await fetch(url, {
        headers: { 'User-Agent': UA, 'Accept': 'application/json' },
        signal: AbortSignal.timeout(15000)
      });
      if (r.status === 429) { await sleep(3000 * (i + 1)); continue; }
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const j = await r.json();
      if (j?.error?.code === 'cirrussearch-too-busy-error') { await sleep(4000 * (i + 1)); continue; }
      return j;
    } catch (e) {
      lastErr = e;
      await sleep(1200 * (i + 1));
    }
  }
  throw lastErr || new Error('重试耗尽');
}

const norm = (u) => (u ? u.replace('https://upload.wikimedia.org/', 'https://thumb.wikimedia.org/').split('?')[0] : u);

function toCand(title, ii, kw) {
  if (!ii) return null;
  if (!/^image\/(jpeg|png)$/.test(ii.mime || '')) return null;
  if ((ii.width || 0) < 640) return null;
  const ratio = ii.width / ii.height;
  if (ratio > 3.4 || ratio < 0.3) return null;
  const em = ii.extmetadata || {};
  return {
    title,
    page: ii.descriptionurl,
    thumb: norm(ii.thumburl || ii.url),
    width: ii.width, height: ii.height,
    license: stripHtml(em.LicenseShortName?.value) || '见来源页',
    artist: stripHtml(em.Artist?.value) || '见来源页',
    desc: stripHtml(em.ImageDescription?.value).slice(0, 160),
    via: '搜索:' + kw
  };
}

async function searchCommons(kw) {
  const u = 'https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrsearch='
    + encodeURIComponent(kw) + '&gsrnamespace=6&gsrlimit=14'
    + '&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=1000';
  const j = await api(u);
  const pages = j?.query?.pages ? Object.values(j.query.pages) : [];
  const out = [];
  for (const p of pages) {
    const c = toCand(p.title, p.imageinfo?.[0], kw);
    if (c) out.push(c);
  }
  return out;
}

async function download(url, dest) {
  const tries = [url, url.replace('https://thumb.wikimedia.org/', 'https://upload.wikimedia.org/')];
  for (const u of tries) {
    try {
      const r = await fetch(u, { headers: { 'User-Agent': UA }, signal: AbortSignal.timeout(25000) });
      if (r.status === 429) { await sleep(3000); continue; }
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const buf = Buffer.from(await r.arrayBuffer());
      // 只收真正的图片：失效的缩略图地址会返回 HTML 错误页
      const isImg = /^ÿØ/.test(buf.subarray(0, 2).toString('latin1')) || buf.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]));
      if (buf.length < 5000 || !isImg) throw new Error('非图片内容');
      await fs.writeFile(dest, buf);
      return { ok: true, bytes: buf.length };
    } catch (e) { /* 换下一个源 */ }
  }
  return { ok: false };
}

const outArg = process.argv.find((a) => a.startsWith('--out='));
const TAG = outArg ? outArg.slice(6) : '';
const partialPath = path.join(RAW, TAG ? `candidates.${TAG}.json` : 'candidates.partial.json');
let existing = {};
try { existing = JSON.parse(await fs.readFile(partialPath, 'utf8')); } catch (_) { /* 首次运行 */ }

const all = { ...existing };
const log = [];
const list = ONLY ? ATTRACTIONS.filter((a) => ONLY.includes(a.id)) : ATTRACTIONS;

for (const a of list) {
  if (!FORCE && existing[a.id] && existing[a.id].length >= 3) {
    console.log(`${a.id} 已有 ${existing[a.id].length} 张，跳过`);
    continue;
  }
  const seen = new Map();
  for (const kw of a.kw.slice(0, 3)) {
    try {
      for (const c of await searchCommons(kw)) if (!seen.has(c.title)) seen.set(c.title, c);
    } catch (e) { log.push(`${a.id} 搜索「${kw}」失败: ${e.message}`); }
    await sleep(350);
  }
  const cands = [...seen.values()].slice(0, 4);
  const kept = [];
  for (let i = 0; i < cands.length; i++) {
    const c = cands[i];
    const ext = /\.png$/i.test(c.thumb) ? 'png' : 'jpg';
    const file = `${a.id}__${i}.${ext}`;
    const dl = await download(c.thumb, path.join(RAW, file));
    await sleep(500);
    if (dl.ok) kept.push({ ...c, file, bytes: dl.bytes, id: a.id, name: a.name });
    else log.push(`${a.id} 下载失败 ${c.title}`);
  }
  all[a.id] = kept;
  const line = `${a.id} ${a.name} 候选 ${kept.length} 张  ${kept.map((k) => k.via).join(' / ')}`;
  console.log(line);
  await fs.appendFile(path.join(RAW, 'progress.log'), line + '\n', 'utf8');
  await fs.writeFile(partialPath, JSON.stringify(all, null, 2), 'utf8');
}

const finalOut = ONLY || TAG ? partialPath : path.join(RAW, 'candidates.json');
await fs.writeFile(finalOut, JSON.stringify(all, null, 2), 'utf8');
console.log('--- 异常 ---\n' + (log.join('\n') || '无'));
console.log('完成 ->', finalOut);
