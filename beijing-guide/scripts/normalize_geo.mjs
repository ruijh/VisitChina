// 北京地理规范化入口（修正旧脚本：旧实现用正则过滤坐标且未按北京边界裁剪，会混入河北等地要素）。
// 现在委托给标准 VectorTile 解码（decode_mvt.mjs）+ Shapely 裁剪与 DEM/贴图生成（normalize_geo.py）。
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const py = process.platform === 'win32' ? 'python' : 'python3';
let r = spawnSync(process.execPath, [path.join(root, 'scripts', 'decode_mvt.mjs')], { cwd: root, stdio: 'inherit' });
if (r.status !== 0) process.exit(r.status ?? 1);
r = spawnSync(py, [path.join(root, 'scripts', 'normalize_geo.py')], { cwd: root, stdio: 'inherit' });
if (r.status !== 0) process.exit(r.status ?? 1);
