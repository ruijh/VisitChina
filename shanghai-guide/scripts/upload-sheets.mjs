// 上传联系表，供视觉工具逐张核验
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
const files = ['shots/sheet_0.jpg', 'shots/sheet_1.jpg', 'shots/sheet_2.jpg', 'shots/sheet_3.jpg'];
const out = {};
for (const f of files) {
  const txt = execFileSync('mcode-tools', ['upload-temp-url', f], { encoding: 'utf8', shell: process.platform === 'win32' });
  // 从输出里提取 JSON
  const m = txt.match(/\{[\s\S]*\}/);
  if (!m) { console.log(f, txt.slice(-300)); continue; }
  const j = JSON.parse(m[0]);
  out[f] = j.temp_url || j.url || j.download_url;
  console.log(f, out[f] ? 'uploaded' : JSON.stringify(j).slice(0, 200));
}
fs.writeFileSync('shots/sheet-urls.json', JSON.stringify(out));