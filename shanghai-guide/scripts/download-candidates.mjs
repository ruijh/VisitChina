// 顺序、限速下载候选缩略图（500px），遇到 429 退避重试
import fs from 'node:fs';
import path from 'node:path';
const UA = { 'User-Agent': 'Shanghai3DGuide/1.0 (offline travel map project) Node.js/24' };
const cands = JSON.parse(fs.readFileSync('photos/candidates.json', 'utf8'));
const dir = path.resolve('photos/candidates');
fs.mkdirSync(dir, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ok = 0, fail = 0;
const t0 = Date.now();
for (const [id, list] of Object.entries(cands)) {
  for (let i = 0; i < list.length; i++) {
    const c = list[i];
    const file = path.join(dir, id + '_' + i + '.jpg');
    c.file = path.basename(file);
    if (fs.existsSync(file) && fs.statSync(file).size > 5000) { delete c.err; continue; }
    const url = c.thumb.replace('thumb.wikimedia.org', 'upload.wikimedia.org');
    let done = false;
    for (let a = 0; a < 4 && !done; a++) {
      try {
        const r = await fetch(url, { headers: UA, signal: AbortSignal.timeout(30000) });
        if (r.status === 429) throw new Error('429');
        if (!r.ok) throw new Error('http ' + r.status);
        const b = Buffer.from(await r.arrayBuffer());
        if (b.length < 5000) throw new Error('too small');
        fs.writeFileSync(file, b);
        delete c.err;
        done = true; ok++;
      } catch (e) {
        c.err = e.message;
        await sleep(e.message === '429' ? 20000 : 3000);
      }
    }
    if (!done) fail++;
    await sleep(1200);
  }
  fs.writeFileSync('photos/candidates.json', JSON.stringify(cands, null, 1));
}
console.log('done ok', ok, 'failed', fail, 'total ms', Date.now() - t0);
