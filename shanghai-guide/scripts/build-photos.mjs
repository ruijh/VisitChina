// 把最终照片裁成 16:10、压缩并以 base64 内联，生成 src/data/photos.js
import fs from 'node:fs';
import sharp from 'sharp';
import path from 'node:path';
process.chdir(path.resolve(import.meta.dirname, '..'));
const meta = JSON.parse(fs.readFileSync('photos/final.json', 'utf8'));
const out = {};
let total = 0;
for (const [id, m] of Object.entries(meta)) {
  const file = 'photos/final/' + id + '.jpg';
  if (!fs.existsSync(file)) { console.log('缺少照片', id); continue; }
  const img = sharp(file);
  const { width, height } = await img.metadata();
  const pos = m.focus ? sharp.strategy.attention : undefined;
  const full = await sharp(file).resize(880, 550, { fit: 'cover', position: m.focus === 'attention' ? pos : m.focus ? { left: Math.round(m.focus[0] * width), top: Math.round(m.focus[1] * height) } : 'centre' }).jpeg({ quality: 80, mozjpeg: true }).toBuffer();
  const thumb = await sharp(file).resize(208, 130, { fit: 'cover', position: m.focus === 'attention' ? pos : m.focus ? { left: Math.round(m.focus[0] * width), top: Math.round(m.focus[1] * height) } : 'centre' }).jpeg({ quality: 74, mozjpeg: true }).toBuffer();
  total += full.length + thumb.length;
  out[id] = { src: 'data:image/jpeg;base64,' + full.toString('base64'), thumb: 'data:image/jpeg;base64,' + thumb.toString('base64'), title: m.title, author: m.author, license: m.license, licenseUrl: m.licenseUrl, page: m.page, desc: m.desc, w: 880, h: 550, src_size: width + 'x' + height };
}
fs.writeFileSync('src/data/photos.js', '// 自动生成：scripts/build-photos.mjs（照片来自 Wikimedia Commons，各自许可）\nexport const PHOTOS = ' + JSON.stringify(out) + ';\n');
console.log('photos', Object.keys(out).length, 'jpeg bytes', (total / 1024 / 1024).toFixed(2) + ' MB', 'module bytes', (fs.statSync('src/data/photos.js').size / 1024 / 1024).toFixed(2) + ' MB');