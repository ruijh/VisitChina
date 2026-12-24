// 打包广西单文件 HTML；所有输入均限定在项目自身的 build/ 与 src/。
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SRC = path.join(ROOT, 'src');
const BUILD = path.join(ROOT, 'build');
const DIST = path.join(ROOT, 'dist');
const OUTPUT = 'guangxi-3d-travel-map.html';
const LICENSE_WARN = '未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）';
const b64 = async (file, mime) => 'data:' + mime + ';base64,' + (await fs.readFile(file)).toString('base64');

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
const unconfirmedIds = [];
let photoBytes = 0;
for (const a of data.attractions) {
  const PRAC = ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'];
  const missPrac = PRAC.filter(k => !a.practical || !String(a.practical[k] || '').trim());
  if (!a.coordNotes || !a.coordSource || !a.objectKind || !a.summary || !a.booking || !Array.isArray(a.highlights) || a.highlights.length < 5 || !Array.isArray(a.tips) || a.tips.length < 3 || missPrac.length) {
    throw new Error('站点 ' + a.id + ' 的看点(>=5)/贴士(>=3)/六项实用字段/代表点类型/坐标来源不完整: 缺 ' + missPrac.join(','));
  }
  if (!Array.isArray(a.sources) || !a.sources.some(u => /^https?:\/\//.test(u))) throw new Error('站点 ' + a.id + ' 缺少可核验来源 URL');
  const ph = a.photo;
  if (!ph || typeof ph.artist !== 'string' || !ph.artist.trim() || typeof ph.license !== 'string' || !String(ph.page || '').startsWith('http') || typeof ph.licenseUnconfirmed !== 'boolean') {
    throw new Error('站点 ' + a.id + ' 的照片元数据不完整（artist/license/page/licenseUnconfirmed）');
  }
  const unconfirmed = ph.licenseStatus === 'unconfirmed' || ph.licenseUnconfirmed === true || ph.usageConfirmed === false;
  if (unconfirmed) {
    if (ph.usageConfirmed !== false || ph.checked !== false) throw new Error('站点 ' + a.id + ' 许可未确认时必须 usageConfirmed:false 且 checked:false');
    if (ph.licenseWarning !== LICENSE_WARN) throw new Error('站点 ' + a.id + ' 许可未确认时必须带确切警示文案');
    unconfirmedIds.push(a.id);
  } else if (ph.checked !== true || ph.usageConfirmed !== true) {
    throw new Error('站点 ' + a.id + ' 已确认开放许可时必须 checked:true 且 usageConfirmed:true');
  }
  if (typeof ph.file !== 'string' || !/^photos\/[^/\\]+\.jpg$/i.test(ph.file)) {
    throw new Error('站点 ' + a.id + ' 缺少有效的 photo.file（须为 build/photos/<文件>.jpg）');
  }
  const file = path.join(BUILD, 'photos', path.basename(ph.file));
  const raw = await fs.readFile(file);
  const head = raw.subarray(0, 3);
  if (!(head[0] === 0xff && head[1] === 0xd8 && head[2] === 0xff)) throw new Error('站点 ' + a.id + ' 的照片不是 JPEG：' + file);
  photoBytes += raw.length;
  ph.src = 'data:image/jpeg;base64,' + raw.toString('base64');
  if (!ph.src) throw new Error('站点 ' + a.id + ' 的照片 src 生成失败：' + file);
  photos++;
}

const css = await fs.readFile(path.join(SRC, 'style.css'), 'utf8');
const tpl = await fs.readFile(path.join(SRC, 'index.template.html'), 'utf8');
for (const marker of ['/*__CSS__*/', '/*__DATA__*/', '/*__APP__*/']) {
  if (!tpl.includes(marker)) throw new Error('HTML 模板缺少标记：' + marker);
}
if (!tpl.includes('window.__GUANGXI_DATA__')) throw new Error('HTML 模板缺少 window.__GUANGXI_DATA__ 注入点');
const res = await build({
  entryPoints: [path.join(SRC, 'main.js')],
  bundle: true,
  format: 'iife',
  minify: true,
  charset: 'utf8',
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
const buf = Buffer.from(html, 'utf8');
const info = {
  project: 'guangxi-guide',
  output: 'dist/' + OUTPUT,
  sha256: crypto.createHash('sha256').update(buf).digest('hex'),
  bytes: buf.byteLength,
  builtAt: new Date().toISOString(),
  stations: data.attractions.length,
  order: data.order,
  photos,
  embeddedPhotos: (html.match(/data:image\/jpeg;base64,/g) || []).length,
  unconfirmedLicense: unconfirmedIds,
  licenseWarning: LICENSE_WARN,
  geo: {
    boundary: 'DataV 450000 + 14 个地市 _full (WGS84)',
    dem: 'Mapzen Terrarium z9 120 tiles',
    osm: 'OpenFreeMap z10 437 tiles clipped'
  }
};
await fs.writeFile(path.join(DIST, 'build-info.json'), JSON.stringify(info, null, 2) + '\n', 'utf8');
const kb = n => (n / 1024).toFixed(0) + ' KB';
console.log('输出', out);
console.log('大小', kb(buf.byteLength), '| sha256', info.sha256);
console.log('应用脚本', kb(js.length), '| 数据', kb(safeJson.length), '| 照片', photos, '/', data.attractions.length, '（原文件', kb(photoBytes) + '）');
console.log('内嵌 JPEG data URL', info.embeddedPhotos, '| 未确认许可站点', unconfirmedIds.join(',') || '无');
