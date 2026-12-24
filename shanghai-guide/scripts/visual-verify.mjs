// 生成最终站点截图联系表并上传，用于视觉复核
import fs from 'node:fs';
import sharp from 'sharp';
import { execFileSync } from 'node:child_process';
const urls = {};
for (let g = 0; g < 4; g++) {
  const comps = [];
  for (let k = 0; k < 6; k++) {
    const idx = g * 6 + k;
    const f = 'shots/station_' + String(idx).padStart(2, '0') + '.png';
    if (!fs.existsSync(f)) continue;
    const buf = await sharp(f).resize(720, 450).jpeg({ quality: 88 }).toBuffer();
    comps.push({ input: buf, left: (k % 2) * 720, top: Math.floor(k / 2) * 450 });
  }
  if (comps.length < 6) continue;
  const out = 'shots/final_stations_' + g + '.jpg';
  await sharp({ create: { width: 1440, height: 1350, channels: 3, background: '#000' } }).composite(comps).jpeg({ quality: 86 }).toFile(out);
  const txt = execFileSync('mcode-tools', ['upload-temp-url', out], { encoding: 'utf8', shell: true });
  const m = txt.match(/\{[\s\S]*\}/);
  if (m) { const j = JSON.parse(m[0]); urls[out] = j.temp_url; console.log(out, 'uploaded'); }
}
fs.writeFileSync('shots/final-station-urls.json', JSON.stringify(urls));