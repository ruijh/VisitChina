// 通用省份模板复制器：只复制代码/包配置，禁止复制数据、研究或照片。
// node scripts/build-template.mjs --target=../another-guide --uid=another --name=省名
// 也支持单个 JSON 元数据参数；ROOT/HERE 始终由脚本自身文件位置求得。
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const opts = argv.length === 1 && argv[0].trim().startsWith('{')
  ? JSON.parse(argv[0])
  : Object.fromEntries(argv.filter(v => v.startsWith('--')).map(v => {
      const body = v.slice(2), split = body.indexOf('=');
      return [split < 0 ? body : body.slice(0, split), split < 0 ? true : body.slice(split + 1)];
    }));
const uid = String(opts.uid || 'hubei').toLowerCase();
const province = String(opts.name || opts.province || '湖北');
const centerLng = Number(opts.centerLng ?? 112.1);
const centerLat = Number(opts.centerLat ?? 31.05);
const scale = Number(opts.scale ?? 19);
const count = Number(opts.count ?? 20);
if (!opts.target) throw new Error('必须传入 --target=<新目录>');
if (!/^[a-z][a-z0-9_]*$/.test(uid)) throw new Error('uid 只能是小写字母开头的 [a-z0-9_] 标识');
if (!province || !Array.from(province).every(c => /[\u3400-\u9fff]/u.test(c))) throw new Error('name 必须是中文省名');
for (const [key, value] of Object.entries({ centerLng, centerLat, scale, count })) {
  if (!Number.isFinite(value)) throw new Error(key + ' 必须为有限数值');
}
if (scale <= 0 || !Number.isInteger(count) || count < 1 || count > 100) throw new Error('scale 须为正，count 须为 1—100 的整数');
const SOURCE = path.resolve(HERE, opts.source || '../hubei-guide');
const TARGET = path.resolve(HERE, opts.target);
const exists = async p => { try { await fs.access(p); return true; } catch { return false; } };
const rel = path.relative(SOURCE, TARGET);
if (rel && !rel.startsWith('..') && !path.isAbsolute(rel) &&
    ['data', 'research', 'photos', 'build', 'dist', 'node_modules'].includes(rel.split(path.sep)[0])) {
  throw new Error('目标不能位于源项目的数据、研究、照片或构建目录');
}
if (await exists(TARGET)) throw new Error('目标目录已存在，拒绝覆盖：' + TARGET);
for (const f of ['src', 'scripts/build.mjs', 'scripts/build_data.py', 'package.json']) {
  if (!await exists(path.join(SOURCE, f))) throw new Error('模板源缺少：' + f);
}
async function copyCode(src, dst) {
  await fs.mkdir(dst, { recursive: true });
  for (const entry of await fs.readdir(src, { withFileTypes: true })) {
    if (['data', 'research', 'photos', 'build', 'dist', 'node_modules'].includes(entry.name)) {
      throw new Error('源码树包含禁止复制目录：' + entry.name);
    }
    if (entry.name === '__pycache__' || entry.name.endsWith('.pyc')) continue;
    const from = path.join(src, entry.name), to = path.join(dst, entry.name);
    if (entry.isDirectory()) await copyCode(from, to);
    else if (entry.isFile()) await fs.copyFile(from, to, fs.constants.COPYFILE_EXCL);
  }
}
const transform = text => {
  const rules = [
    ['__HUBEI_DATA__', '__' + uid.toUpperCase() + '_DATA__'],
    ['__hubeiMap', '__' + uid + 'Map'],
    ['hubei-guide', uid + '-guide'],
    ['hubei-3d-travel-map.html', uid + '-3d-travel-map.html'],
    ['hubei_full.json', uid + '_full.json'],
    ['hubei_outline.json', uid + '_outline.json'],
    ["choices=['hubei'", "choices=['" + uid + "']"],
    ["default='hubei'", "default='" + uid + "'"],
    ['共 20 站', '共 ' + count + ' 站'],
    ['全部 20 站', '全部 ' + count + ' 站'],
    ['定义 20 站', '定义 ' + count + ' 站'],
    ['20 个不重复的站点', count + ' 个不重复的站点'],
    ['输出 20 站', '输出 ' + count + ' 站'],
    ['20 个真实景点', count + ' 个真实景点'],
    ['.size !== 20', '.size !== ' + count],
    ['length !== 20', 'length !== ' + count],
    ['EXPECTED_STATIONS = 20', 'EXPECTED_STATIONS = ' + count],
    ['export const CENTER = { lng: 112.1, lat: 31.05 };', 'export const CENTER = { lng: ' + centerLng + ', lat: ' + centerLat + ' };'],
    ['export const SCALE = 19.0;', 'export const SCALE = ' + scale + ';'],
    ['湖北', province],
  ];
  for (const [oldValue, newValue] of rules) text = text.replaceAll(oldValue, newValue);
  return text;
};
try {
  await copyCode(path.join(SOURCE, 'src'), path.join(TARGET, 'src'));
  await fs.mkdir(path.join(TARGET, 'scripts'), { recursive: true });
  for (const f of ['build.mjs', 'build_data.py']) {
    await fs.copyFile(path.join(SOURCE, 'scripts', f), path.join(TARGET, 'scripts', f), fs.constants.COPYFILE_EXCL);
  }
  for (const f of ['package.json', 'package-lock.json']) {
    if (await exists(path.join(SOURCE, f))) await fs.copyFile(path.join(SOURCE, f), path.join(TARGET, f));
  }
  for (const f of ['src/index.template.html', 'src/main.js', 'src/geo.js', 'scripts/build.mjs', 'scripts/build_data.py']) {
    const abs = path.join(TARGET, f);
    const original = await fs.readFile(abs, 'utf8');
    const newline = original.includes(String.fromCharCode(13, 10)) ? String.fromCharCode(13, 10) : String.fromCharCode(10);
    await fs.writeFile(abs, transform(original).replace(/\r?\n/g, newline), 'utf8');
  }
  for (const f of ['package.json', 'package-lock.json']) {
    const abs = path.join(TARGET, f);
    if (!await exists(abs)) continue;
    const original = await fs.readFile(abs, 'utf8');
    const newline = original.includes(String.fromCharCode(13, 10)) ? String.fromCharCode(13, 10) : String.fromCharCode(10);
    const pkg = JSON.parse(original);
    pkg.name = uid + '-guide';
    if (pkg.packages && pkg.packages['']) pkg.packages[''].name = uid + '-guide';
    if (f === 'package.json' && pkg.scripts) delete pkg.scripts.verify;
    for (const deps of [pkg.dependencies, pkg.devDependencies]) {
      if (!deps) continue;
      for (const dep of ['playwright', 'playwright-core', 'puppeteer-core', 'sharp']) delete deps[dep];
    }
    await fs.writeFile(abs, (JSON.stringify(pkg, null, 2) + newline).replace(/\n/g, newline), 'utf8');
  }
} catch (e) {
  await fs.rm(TARGET, { recursive: true, force: true });
  throw e;
}
console.log(JSON.stringify({ target: TARGET, uid, province, count, centerLng, centerLat, scale }, null, 2));
