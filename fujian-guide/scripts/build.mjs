// 打包单文件 HTML；所有输入均限定在项目自身的 build/ 与 src/。
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SRC = path.join(ROOT, 'src');
const BUILD = path.join(ROOT, 'build');
const DIST = path.join(ROOT, 'dist');
const OUTPUT = 'fujian-3d-travel-map.html';
const b64 = async (file, mime) => `data:${mime};base64,${(await fs.readFile(file)).toString('base64')}`;

const data = JSON.parse(await fs.readFile(path.join(BUILD, 'data.json'), 'utf8'));
if (!Array.isArray(data.attractions) || data.attractions.length !== 20 || new Set(data.attractions.map(a => a.id)).size !== 20) {
  throw new Error('build/data.json 必须包含 20 个不重复的站点');
}
if (!Array.isArray(data.order) || data.order.length !== 20 || new Set(data.order).size !== 20 ||
    data.order.some(id => !data.attractions.some(a => a.id === id))) {
  throw new Error('build/data.json 的 order 必须是全部 20 站的无重复排列');
}
data.assets = {
  terrain: await b64(path.join(BUILD, 'terrain.jpg'), 'image/jpeg'),
  normal: await b64(path.join(BUILD, 'normal.jpg'), 'image/jpeg'),
  mask: await b64(path.join(BUILD, 'mask.png'), 'image/png')
};

let photos = 0;
for (const a of data.attractions) {
  if (!a.coordNotes || !a.coordSource || !a.objectKind || !a.summary || !a.practical?.ticket || !a.practical?.booking || !a.practical?.hours || !a.practical?.transport || !a.practical?.bestSeason || !a.practical?.duration || !Array.isArray(a.highlights) || a.highlights.length < 5 || !Array.isArray(a.tips) || a.tips.length < 3) {
    throw new Error(`站点 ${a.id} 的看点/贴士/实用信息/坐标来源不完整`);
  }
  if (!a.photo || typeof a.photo.file !== 'string' || !/^photos\/[^/\\]+\.jpg$/i.test(a.photo.file) || !a.photo.artist || !a.photo.license || !a.photo.page || a.photo.checked !== true || !('licenseWarning' in a.photo) || a.photo.usageConfirmed !== true) {
    throw new Error(`站点 ${a.id} 缺少有效的 photo.file（须为 build/photos/<文件>.jpg）`);
  }
  const file = path.join(BUILD, 'photos', path.basename(a.photo.file));
  // 读文件失败即终止：绝不静默生成 photo=null 或空 src。
  a.photo.src = await b64(file, 'image/jpeg');
  if (a.photo.licenseWarning === '' && a.photo.usageConfirmed !== true) throw new Error('未确认开放许可的照片必须带明确警示：' + a.id);
  if (!a.photo.src) throw new Error(`站点 ${a.id} 的照片 src 生成失败：${file}`);
  photos++;
}

const css = await fs.readFile(path.join(SRC, 'style.css'), 'utf8');
const tpl = await fs.readFile(path.join(SRC, 'index.template.html'), 'utf8');
for (const marker of ['/*__CSS__*/', '/*__DATA__*/', '/*__APP__*/']) {
  if (!tpl.includes(marker)) throw new Error('HTML 模板缺少标记：' + marker);
}
const res = await build({
  entryPoints: [path.join(SRC, 'main.js')],
  bundle: true,
  format: 'iife',
  minify: true,
  target: ['es2020'],
  write: false,
  legalComments: 'none',
  logLevel: 'warning'
});
const js = res.outputFiles[0].text;
const safeJson = JSON.stringify(data).replace(/<\//g, '<\\/');
const safeJs = js.replace(/<\/script/gi, '<\\/script');
const html = tpl
  .replace('/*__CSS__*/', () => css)
  .replace('/*__DATA__*/', () => safeJson)
  .replace('/*__APP__*/', () => safeJs);
await fs.mkdir(DIST, { recursive: true });
const out = path.join(DIST, OUTPUT);
await fs.writeFile(out, html, 'utf8');
const kb = n => (n / 1024).toFixed(0) + ' KB';
console.log('输出', out);
console.log('大小', kb(Buffer.byteLength(html)), '| 应用脚本', kb(js.length), '| 照片', photos, '/', data.attractions.length);
