// 北京独立构建入口：标准解码 MVT -> 规范化边界/DEM/纹理 -> 生成 build 数据 -> 打包单文件 HTML。
// 所有输入输出严格限定在 E:/3D地图/beijing-guide 内。
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const py = process.platform === 'win32' ? 'python' : 'python3';
const steps = [
  ['MVT 标准解码 (z/x/y -> WGS84)', process.execPath, [path.join(root, 'scripts', 'decode_mvt.mjs')]],
  ['边界/DEM/OSM 规范化与地形纹理', py, [path.join(root, 'scripts', 'normalize_geo.py')]],
  ['生成 build/data.json 与 build/photos', py, [path.join(root, 'scripts', 'build_data.py')]],
  ['打包单文件 HTML', process.execPath, [path.join(root, 'scripts', 'build.mjs')]]
];
for (const [label, cmd, args] of steps) {
  console.log('== ' + label + ' ==');
  const r = spawnSync(cmd, args, { cwd: root, stdio: 'inherit', env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
  if (r.error) { console.error('FAILED', label, r.error.message); process.exit(1); }
  if (r.status !== 0) process.exit(r.status ?? 1);
}
console.log('北京构建完成：dist/beijing-3d-travel-map.html');
