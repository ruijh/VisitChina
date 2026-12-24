// 打包海南单文件 HTML；输入仅限本目录 build/、src/、data/attractions.json。不使用任何外部链接资源。
import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SRC = path.join(ROOT, 'src');
const BUILD = path.join(ROOT, 'build');
const DIST = path.join(ROOT, 'dist');
const OUTPUT = 'hainan-3d-travel-map.html';
const WARN = '未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）';
const sha256 = (buf) => crypto.createHash('sha256').update(buf).digest('hex');
const b64 = async (file, mime) => `data:${mime};base64,${(await fs.readFile(file)).toString('base64')}`;

const data = JSON.parse(await fs.readFile(path.join(BUILD, 'data.json'), 'utf8'));
if (!Array.isArray(data.attractions) || data.attractions.length !== 20 || new Set(data.attractions.map(a => a.id)).size !== 20) throw new Error('build/data.json 必须包含 20 个不重复的站点');
if (!Array.isArray(data.order) || data.order.length !== 20 || new Set(data.order).size !== 20 || data.order.some(id => !data.attractions.some(a => a.id === id))) throw new Error('build/data.json 的 order 必须是全部 20 站的无重复排列');
if (!Array.isArray(data.province) || !data.province.length || !Array.isArray(data.prefectures) || data.prefectures.length !== 18) throw new Error('省域或 18 市县边界缺失');
if (!Array.isArray(data.cities) || data.cities.length < 10) throw new Error('城市标注不足');

for (const key of ['terrain', 'normal', 'mask']) {
  const file = path.join(BUILD, key === 'mask' ? 'mask.png' : key + '.jpg');
  const st = await fs.stat(file);
  if (st.size < 1000) throw new Error('底图资源为空：' + file);
  data.assets = data.assets || {};
  data.assets[key] = await b64(file, key === 'mask' ? 'image/png' : 'image/jpeg');
}

const PRAC = ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'];
const info = { generatedAt: new Date().toISOString(), output: OUTPUT, dataSha256: '', htmlSha256: '', bytes: 0, stops: [], order: data.order.slice(), photos: [], unconfirmedLicenses: [], licenseNotice: WARN };
let photos = 0;
for (const id of data.order) {
  const a = data.attractions.find(x => x.id === id);
  if (!a) throw new Error('order 中的站点不在 attractions：' + id);
  const missPrac = PRAC.filter(k => !a.practical || !String(a.practical[k] || '').trim());
  if (!a.coordNotes || !a.coordSource || !a.objectKind || !a.summary || !a.booking || !/非.*(精确|米级)/.test(a.objectKind + (a.coordNotes || '')) && !a.coordNotes || !Array.isArray(a.highlights) || a.highlights.length < 5 || !Array.isArray(a.tips) || a.tips.length < 3 || missPrac.length) {
    throw new Error(`站点 ${a.id} 的看点(>=5)/贴士(>=3)/六项实用字段/代表点类型/坐标来源不完整: 缺 ${missPrac.join(',')}`);
  }
  if (!Array.isArray(a.sources) || !a.sources.some(u => /^https?:\/\//.test(u))) throw new Error(`站点 ${a.id} 缺少可核验来源 URL`);
  const p = a.photo;
  if (!p || typeof p.author !== 'string' || !p.author.trim() || typeof p.license !== 'string' || !p.license.trim() || !String(p.sourcePage || '').startsWith('http')) throw new Error(`站点 ${a.id} 照片元数据不完整（author/license/sourcePage）`);
  if (typeof p.usageConfirmed !== 'boolean' || typeof p.licenseUnconfirmed !== 'boolean' || p.checked !== true || !p.checkedScope || !p.visualEvidence || !/^[0-9a-f]{64}$/.test(p.sha256 || '')) throw new Error(`站点 ${a.id} 照片核验字段不完整（usageConfirmed/licenseUnconfirmed/checked/checkedScope/visualEvidence/sha256）`);
  if (p.usageConfirmed === false || p.licenseUnconfirmed === true) {
    if (!String(p.licenseWarning || '').includes('未确认开放许可')) throw new Error(`未确认许可站点 ${a.id} 缺少许可警示文案`);
    if (p.licenseWarning !== WARN) throw new Error(`站点 ${a.id} 许可警示文案与规范不一致`);
    info.unconfirmedLicenses.push(a.id);
  }
  if (!/^photos\/[a-z0-9_-]+\.jpg$/i.test(p.file || '') || path.basename(p.file) !== a.id + '.jpg') throw new Error(`站点 ${a.id} photo.file 不合法：${p.file}`);
  const file = path.join(BUILD, 'photos', path.basename(p.file));
  const buf = await fs.readFile(file);
  const embSha = sha256(buf);
  if (eieSha(embSha, p) === false) throw new Error(`站点 ${a.id} 内嵌照片与 embeddedSha256 不一致`);
  if (buf.length > 600 * 1024) throw new Error(`站点 ${a.id} 内嵌照片过大（${buf.length} 字节）`);
  if (buf[0] !== 0xff || buf[1] !== 0xd8) throw new Error(`站点 ${a.id} 内嵌照片不是 JPEG`);
  a.photo.src = await b64(file, 'image/jpeg');
  if (!a.photo.src.startsWith('data:image/jpeg;base64,')) throw new Error(`站点 ${a.id} 的照片 src 生成失败：${file}`);
  info.photos.push({ id: a.id, name: a.name, file: p.file, width: p.w, height: p.h, origW: p.origW, origH: p.origH, bytes: buf.length, sha256: p.sha256, embeddedSha256: p.embeddedSha256, author: p.author, license: p.license, licenseUrl: p.licenseUrl, sourcePage: p.sourcePage, usageConfirmed: p.usageConfirmed, checked: p.checked, visualEvidence: p.visualEvidence });
  info.stops.push({ order: info.stops.length + 1, id: a.id, name: a.name, tier: a.tier, lat: a.lat, lng: a.lng });
  photos++;
}
function eieSha(embSha, p) { return embSha === p.embeddedSha256; }

const css = await fs.readFile(path.join(SRC, 'style.css'), 'utf8');
const tpl = await fs.readFile(path.join(SRC, 'index.template.html'), 'utf8');
for (const marker of ['/*__CSS__*/', '/*__DATA__*/', '/*__APP__*/']) if (!tpl.includes(marker)) throw new Error('HTML 模板缺少标记：' + marker);
const res = await build({ entryPoints: [path.join(SRC, 'main.js')], bundle: true, format: 'iife', minify: true, charset: 'utf8', target: ['es2020'], write: false, legalComments: 'none', logLevel: 'warning' });
const js = res.outputFiles[0].text;
const safeJson = JSON.stringify(data).replace(/<\//g, '<\\/');
const safeJs = js.replace(/<\/script/gi, '<\\/script');
const html = tpl.replace('/*__CSS__*/', () => css).replace('/*__DATA__*/', () => safeJson).replace('/*__APP__*/', () => safeJs);
for (const bad of [/<script[^>]+src=/i, /<link[^>]+href=/i, /https?:\/\/(?!www\.w3\.org)/.test(html.replace(/href="https?:[^"]*"/g, '').replace(/"https?:[^"]*"/g, '')) ? /$/ : /$^/]) { if (bad.test(html)) throw new Error('HTML 含疑似外链资源：' + bad); }
await fs.mkdir(DIST, { recursive: true });
const out = path.join(DIST, OUTPUT);
await fs.writeFile(out, html, 'utf8');
const buf = await fs.readFile(out);
info.bytes = buf.length;
info.htmlSha256 = sha256(buf);
info.dataSha256 = sha256(await fs.readFile(path.join(BUILD, 'data.json')));
info.stationCount = data.attractions.length;
info.photoCount = photos;
info.checkedCount = data.attractions.filter(a => a.photo.checked === true).length;
info.usageConfirmedCount = data.attractions.filter(a => a.photo.usageConfirmed === true).length;
info.assetBytes = { terrain: (await fs.stat(path.join(BUILD, 'terrain.jpg'))).size, normal: (await fs.stat(path.join(BUILD, 'normal.jpg'))).size, mask: (await fs.stat(path.join(BUILD, 'mask.png'))).size };
await fs.writeFile(path.join(DIST, 'build-info.json'), JSON.stringify(info, null, 1), 'utf8');
const kb = n => (n / 1024).toFixed(0) + ' KB';
console.log('输出', out);
console.log('大小', kb(buf.length), '| 应用脚本', kb(js.length), '| 照片', photos, '/', data.attractions.length, '| 未确认许可站点', info.unconfirmedLicenses.join(',') || '无');
console.log('htmlSha256', info.htmlSha256);
