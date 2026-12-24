// 按人工核对结果选定每个景点的照片，写出 data/selected_photos.json
import fs from 'node:fs/promises';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const RAW = path.join(ROOT, 'assets', 'raw');
const UA = 'Anhui3DTravelMap/1.0 (educational demo; local build script)';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// idx: 取已下载候选中的第几张；title: 按 Commons 文件名另行下载；frame: 从视频截帧
const PICKS = {
  huangshan: { idx: 0 },
  hongcun: { idx: 0 },
  xidi: { idx: 1 },
  jiuhuashan: { idx: 0 },
  tianzhushan: { idx: 0 },
  tiantangzhai: { idx: 0 },
  huizhou_gucheng: { idx: 2 },
  tangyue: { idx: 2 },
  chengkan: { idx: 3 },
  xinanjiang: { title: 'File:流经歙县的新安江 - panoramio.jpg' },
  qiyunshan: { idx: 0 },
  taipinghu: { idx: 0 },
  longchuan: { idx: 0 },
  langyashan: { title: 'File:滁州琅琊山 - panoramio.jpg' },
  sanhe: { idx: 1 },
  chaohu: { idx: 0 },
  caishiji: { idx: 0 },
  huaxilou: { idx: 0 },
  balihe: { title: 'File:2019年1月7日 安徽颍上八里河渔场冬捕开网 每天有10多万鲜鱼上岸.webm', frame: true },
  wuhu_fangte: { idx: 3 },
  zhaji: { idx: 3 },
  taohuatan: { title: 'File:Jingxian Taohuatan 2017.08.19 06-47-25.jpg' },
  huihang_gudao: { idx: 0 },
  yuliangba: { idx: 0 },
  guiniujiang: { title: 'File:20120406池州石台县牯牛降北面溪水 - panoramio.jpg', note: '全景图，已居中裁切' },
  taijidong: { title: 'File:安徽省宣城市广德太极洞-洞口 - panoramio.jpg' },
  baogongyuan: { idx: 2 },
  anhui_museum: { idx: 1 },
  shouxian: { idx: 0 },
  bagongshan: { idx: 1 },
  caocao_yunbingdao: { idx: 1, note: '运兵道为地下通道，Commons 暂无景区实拍；此图为亳州曹操雕塑' }
};

const strip = (s) => String(s || '').replace(/<[^>]*>/g, '').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();

async function retry(fn, tries = 4) {
  let last;
  for (let i = 0; i < tries; i++) {
    try { return await fn(); } catch (e) { last = e; await sleep(2500 * (i + 1)); }
  }
  throw last;
}

async function info(title) {
  const u = 'https://commons.wikimedia.org/w/api.php?action=query&format=json&titles=' + encodeURIComponent(title)
    + '&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=1200';
  const r = await fetch(u, { headers: { 'User-Agent': UA }, signal: AbortSignal.timeout(25000) });
  const j = await r.json();
  const p = Object.values(j?.query?.pages || {})[0];
  const ii = p?.imageinfo?.[0];
  if (!ii) throw new Error('未找到 ' + title);
  const em = ii.extmetadata || {};
  return {
    title: p.title,
    page: ii.descriptionurl,
    url: (ii.thumburl || ii.url).split('?')[0],
    origUrl: (ii.url || '').split('?')[0],
    license: strip(em.LicenseShortName?.value) || '见来源页',
    artist: strip(em.Artist?.value) || '见来源页',
    desc: strip(em.ImageDescription?.value).slice(0, 160),
    mime: ii.mime
  };
}

async function dl(url, dest) {
  for (const u of [url, url.replace('https://thumb.wikimedia.org/', 'https://upload.wikimedia.org/')]) {
    try {
      const r = await fetch(u, { headers: { 'User-Agent': UA }, signal: AbortSignal.timeout(60000) });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const buf = Buffer.from(await r.arrayBuffer());
      await fs.writeFile(dest, buf);
      return buf.length;
    } catch (e) { /* 换源 */ }
  }
  throw new Error('下载失败 ' + url);
}

const cands = JSON.parse(await fs.readFile(path.join(RAW, 'candidates.json'), 'utf8'));
const out = {};
for (const [id, pick] of Object.entries(PICKS)) {
  if (pick.idx !== undefined) {
    const c = cands[id]?.[pick.idx];
    if (!c) { console.log('!! 缺少候选', id, pick.idx); continue; }
    out[id] = { file: c.file, title: c.title, artist: c.artist, license: c.license, page: c.page, desc: c.desc, note: pick.note || '' };
    console.log(id, '候选#' + pick.idx, c.title);
  } else {
    const meta = await retry(() => info(pick.title));
    await sleep(700);
    if (pick.frame) {
      const webm = path.join(RAW, id + '__src.webm');
      const jpg = id + '__pick.jpg';
      await retry(() => dl(meta.origUrl || meta.url, webm));
      execFileSync('ffmpeg', ['-y', '-ss', '00:00:06', '-i', webm, '-frames:v', '1', '-q:v', '3', path.join(RAW, jpg)], { stdio: 'ignore' });
      out[id] = { file: jpg, title: meta.title, artist: meta.artist, license: meta.license, page: meta.page, desc: meta.desc, note: '视频截帧' };
    } else {
      const jpg = id + '__pick.jpg';
      const n = await retry(() => dl(meta.url, path.join(RAW, jpg)));
      out[id] = { file: jpg, title: meta.title, artist: meta.artist, license: meta.license, page: meta.page, desc: meta.desc, note: pick.note || '' };
      console.log(id, '下载', meta.title, n, 'bytes');
    }
    await sleep(700);
  }
}
await fs.writeFile(path.join(ROOT, 'data', 'selected_photos.json'), JSON.stringify(out, null, 2), 'utf8');
console.log('已选', Object.keys(out).length, '张');
