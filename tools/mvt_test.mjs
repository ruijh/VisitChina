// mvt.mjs 的自检：解码样例瓦片，逐层打印要素数与点数；任何一层异常都会在这里暴露
// 用法：node tools/mvt_test.mjs [瓦片路径]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { decodeTile } from './mvt.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const file = process.argv[2] || path.join(ROOT, 'assets', 'geo', 'ofm', '10', '846', '417.pbf');
const buf = fs.readFileSync(file);
console.log('tile bytes', buf.length, 'first', buf.subarray(0, 4).toString('hex'));
const layers = decodeTile(buf);
for (const L of layers) {
  const types = {};
  let pts = 0;
  for (const f of L.features) {
    types[f.type] = (types[f.type] || 0) + 1;
    pts += f.geom.reduce((s, r) => s + r.length, 0);
  }
  const sample = L.features.find((f) => Object.keys(f.props).length > 2);
  console.log(L.name.padEnd(20), 'features', String(L.features.length).padStart(5), 'pts', String(pts).padStart(6), 'types', JSON.stringify(types), 'sample', JSON.stringify(sample ? sample.props : {}).slice(0, 220));
}
