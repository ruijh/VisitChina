// 把候选照片拼成联系表，供逐张核验（每行一个景点，最多 5 张）
import fs from 'node:fs';
import sharp from 'sharp';
const cands = JSON.parse(fs.readFileSync('photos/candidates.json', 'utf8'));
const ids = Object.keys(cands);
const CW = 240, CH = 160, LH = 22, PER = 6;
const group = Number(process.argv[2] || 0);
const part = ids.slice(group * PER, group * PER + PER);
const W = CW * 5, H = part.length * (CH + LH);
const composites = [];
let svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + H + '">';
svg += '<rect width="100%" height="100%" fill="#101828"/>';
for (const [r, id] of part.entries()) {
  const y0 = r * (CH + LH);
  svg += '<text x="6" y="' + (y0 + 16) + '" font-family="sans-serif" font-size="14" fill="#ffd76a">' + id + '</text>';
  const list = cands[id];
  for (let i = 0; i < 5; i++) {
    const x = i * CW;
    svg += '<text x="' + (x + CW - 22) + '" y="' + (y0 + 16) + '" font-family="sans-serif" font-size="14" fill="#ffffff">' + i + '</text>';
    const c = list[i];
    const file = c && 'photos/candidates/' + id + '_' + i + '.jpg';
    if (c && file && fs.existsSync(file)) {
      composites.push({ input: await sharp(file).resize(CW - 4, CH, { fit: 'cover' }).jpeg().toBuffer(), left: x + 2, top: y0 + LH });
    } else {
      svg += '<rect x="' + (x + 2) + '" y="' + (y0 + LH) + '" width="' + (CW - 4) + '" height="' + CH + '" fill="#26324d"/>';
      svg += '<text x="' + (x + 90) + '" y="' + (y0 + LH + 86) + '" font-family="sans-serif" font-size="13" fill="#8fa3c8">' + (c ? (c.err || '未下载') : '无') + '</text>';
    }
  }
}
svg += '</svg>';
composites.unshift({ input: Buffer.from(svg), left: 0, top: 0 });
const out = 'shots/sheet_' + group + '.jpg';
await sharp({ create: { width: W, height: H, channels: 3, background: '#101828' } }).composite(composites).jpeg({ quality: 82 }).toFile(out);
console.log('wrote', out, W + 'x' + H, part.join(','));