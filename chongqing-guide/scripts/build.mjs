// 重庆市 3D 旅行导览地图：构建单文件离线 HTML（所有输入限定在本项目 data/、photos/final/、build/、src/）
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { build } from 'esbuild';
import sharp from 'sharp';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SRC = path.join(ROOT, 'src'), BUILD = path.join(ROOT, 'build'), DIST = path.join(ROOT, 'dist');
const OUTPUT = 'chongqing-3d-travel-map.html', TITLE = '重庆 · 3D 旅行导览地图';
const BUILT_AT = process.env.SOURCE_DATE_EPOCH ? new Date(Number(process.env.SOURCE_DATE_EPOCH) * 1000).toISOString() : '2026-12-24T03:00:00.000Z';
const sha256 = (buf) => crypto.createHash('sha256').update(buf).digest('hex');
const b64 = async (file, mime) => 'data:' + mime + ';base64,' + (await fs.readFile(file)).toString('base64');

// 1) 从 data/、photos/final/ 重新构建 build/data.json、地形纹理与待内嵌照片
const py = spawnSync('python', [path.join('scripts', 'build_data.py')], { cwd: ROOT, stdio: 'inherit', windowsHide: true });
if (py.error) throw py.error;
if (py.status !== 0) throw new Error('scripts/build_data.py 执行失败，退出码 ' + py.status);

const data = JSON.parse(await fs.readFile(path.join(BUILD, 'data.json'), 'utf8'));
const stationsRaw = JSON.parse(await fs.readFile(path.join(ROOT, 'data', 'stations.json'), 'utf8'));
const finalIndex = JSON.parse(await fs.readFile(path.join(ROOT, 'photos', 'final', 'index.json'), 'utf8'));
if (!Array.isArray(data.attractions) || data.attractions.length !== 20 || new Set(data.attractions.map(a => a.id)).size !== 20) throw new Error('必须包含 20 个不重复站点');
if (!Array.isArray(data.order) || data.order.length !== 20 || new Set(data.order).size !== 20 || data.order.some(id => !data.attractions.some(a => a.id === id))) throw new Error('order 必须是 20 站无重复排列');
if (stationsRaw.stations.length !== 20 || Object.keys(finalIndex).length !== 20) throw new Error('stations.json 或 photos/final/index.json 不是 20 站');
const stationOrder = [...stationsRaw.stations].sort((a, b) => a.order - b.order).map(s => s.id);
if (JSON.stringify(stationOrder) !== JSON.stringify(data.order)) throw new Error('order 与 stations.json 的 order 字段不一致');

const PRAC = ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'];
const stationInfo = []; const warnings = [];
for (const a of data.attractions) {
  const miss = PRAC.filter(k => !String(a.practical?.[k] || '').trim());
  if (!a.name || !a.district || !a.kindLabel || !a.coordNote || !a.summary || !Array.isArray(a.highlights) || a.highlights.length < 5 || !Array.isArray(a.tips) || a.tips.length < 3 || miss.length) throw new Error('站点字段不完整: ' + a.id + ' 缺 ' + miss.join(','));
  if (!Array.isArray(a.sources) || !a.sources.some(u => /^https?:\/\//.test(u))) throw new Error('站点缺可核验来源 URL: ' + a.id);
  const ph = a.photo;
  if (!ph || !ph.artist || !ph.license || !ph.sourcePage?.startsWith('https://commons.wikimedia.org/wiki/File:') || !ph.sourcePage || typeof ph.usageConfirmed !== 'boolean' || ph.checked !== true || !ph.checkedScope || !ph.caption) throw new Error('照片元数据不完整: ' + a.id);
  if (ph.usageConfirmed && !ph.licenseUrl) throw new Error('已确认开放许可但缺 licenseUrl: ' + a.id);
  if (!ph.usageConfirmed) {
    if (!ph.licenseWarning) throw new Error('未确认许可必须保留 licenseWarning: ' + a.id);
    warnings.push(a.id);
  }
  const fi = finalIndex[a.id];
  if (!fi || fi.file !== 'photos/final/' + a.id + '.jpg') throw new Error('终图索引缺站或引用了非终图路径: ' + a.id);
  const srcBuf = await fs.readFile(path.join(ROOT, fi.file));
  if (sha256(srcBuf) !== ph.sha256 || ph.sha256 !== fi.finalSha256) throw new Error('终图 sha256 与索引不一致: ' + a.id);
  const embFile = path.join(BUILD, 'photos', a.id + '.jpg');
  const embBuf = await fs.readFile(embFile);
  const meta = await sharp(embBuf).metadata();
  if (meta.format !== 'jpeg' || !(meta.width >= 400) || !(meta.height >= 400)) throw new Error('内嵌照片 JPEG/尺寸不达标: ' + a.id);
  ph.src = 'data:image/jpeg;base64,' + embBuf.toString('base64');
  stationInfo.push({ order: data.order.indexOf(a.id) + 1, id: a.id, name: a.name, district: a.district, photo: fi.file, embedded: 'build/photos/' + a.id + '.jpg', embeddedBytes: embBuf.length, embeddedWidth: meta.width, embeddedHeight: meta.height, sourceSha256: ph.sha256, artist: ph.artist, license: ph.license, licenseUrl: ph.licenseUrl, sourcePage: ph.sourcePage, usageConfirmed: ph.usageConfirmed, checked: ph.checked });
}
if (stationInfo.filter(x => x.usageConfirmed).length + warnings.length !== 20) throw new Error('许可状态统计异常');

// 2) 内联地形纹理与 data URI
data.assets = {
  terrain: await b64(path.join(BUILD, 'terrain.jpg'), 'image/jpeg'),
  normal: await b64(path.join(BUILD, 'normal.jpg'), 'image/jpeg'),
  mask: await b64(path.join(BUILD, 'mask.png'), 'image/png')
};
data.build = { province: '重庆市', title: TITLE, generatedAt: BUILT_AT };

// 3) esbuild 打包应用脚本并注入单文件 HTML
const css = await fs.readFile(path.join(SRC, 'style.css'), 'utf8');
const tpl = await fs.readFile(path.join(SRC, 'index.template.html'), 'utf8');
for (const marker of ['/*__CSS__*/', '/*__DATA__*/', '/*__APP__*/']) if (!tpl.includes(marker)) throw new Error('HTML 模板缺标记: ' + marker);
const res = await build({
  entryPoints: [path.join(SRC, 'main.js')], bundle: true, format: 'iife', minify: true, charset: 'utf8',
  target: ['es2020'], write: false, legalComments: 'none', logLevel: 'warning'
});
const js = res.outputFiles[0].text;
const safeJson = JSON.stringify(data).replace(/<\//g, '<\\/');
const safeJs = js.replace(/<\/script/gi, '<\\/script');
const html = tpl.replace('/*__CSS__*/', () => css).replace('/*__DATA__*/', () => safeJson).replace('/*__APP__*/', () => safeJs);

// 4) 构建期最小自检（完整 Puppeteer 验收由下一轮 scripts/verify.mjs 负责）
const problems = [];
if (!html.includes('<title>重庆 · 3D 旅行导览地图</title>')) problems.push('标题不含重庆');
if (!html.includes('window.__chongqingMap')) problems.push('缺少 window.__chongqingMap');
if (!html.includes('window.__CHONGQING_DATA__')) problems.push('缺少 window.__CHONGQING_DATA__');
if (!html.includes('未确认开放许可')) problems.push('缺少未确认许可警示文案');
if (!html.includes('以官方当日公告为准')) problems.push('缺少动态信息免责文案');
if (!html.includes('checkedScope') || !html.includes('licenseUrl')) problems.push('许可/核验字段未进入页面脚本');
if (/<script[^>]+\bsrc\s*=/i.test(html)) problems.push('存在外链 script');
if (/<link[^>]+\bhref\s*=/i.test(html)) problems.push('存在 link 外链样式');
if (/<img[^>]+\bsrc\s*=\s*["']https?:/i.test(html)) problems.push('存在外链图片');
if (/url\(\s*["']?https?:/i.test(html)) problems.push('CSS 存在外链资源');
if (/安徽|anhui|ANHUI|福建|fujian|FUJIAN/.test(html)) problems.push('残留模板省份标记');
if (/candidates\/|_rejected/.test(html)) problems.push('引用了候选/废弃图路径');
if (data.attractions.some(a => !/^data:image\/jpeg;base64,/.test(a.photo.src || ''))) problems.push('存在未内嵌的站点照片');
if (new Set(data.attractions.map(a => a.photo.src)).size !== 20) problems.push('内嵌照片不是 20 张唯一 JPEG');
if (problems.length) throw new Error('构建自检失败: ' + problems.join('; '));

// 5) 落盘 HTML 与 build-info.json
await fs.mkdir(DIST, { recursive: true });
const outFile = path.join(DIST, OUTPUT);
const buf = Buffer.from(html, 'utf8');
await fs.writeFile(outFile, buf);
const hash = sha256(buf);
const out = path.join(ROOT, 'photos', 'final', 'index.json');
const info = {
  province: '重庆市', title: TITLE, output: 'dist/' + OUTPUT, format: 'single-file-html', offline: true, iframeEmbeddable: true,
  sha256: hash, bytes: buf.length, generatedAt: BUILT_AT,
  stations: data.attractions.length, order: data.order, embeddedPhotos: data.attractions.length, externalResources: 0,
  photoEncoding: 'data:image/jpeg;base64', photoEmbedMaxEdge: 800,
  sourceHashes: {
    stationsJson: sha256(await fs.readFile(path.join(ROOT, 'data', 'stations.json'))),
    finalIndexJson: sha256(await fs.readFile(out)),
    dataJson: sha256(await fs.readFile(path.join(BUILD, 'data.json'))),
    appJs: sha256(Buffer.from(js, 'utf8')), css: sha256(Buffer.from(css, 'utf8'))
  },
  embeddedAssets: {
    terrain: { file: 'build/terrain.jpg', bytes: (await fs.stat(path.join(BUILD, 'terrain.jpg'))).size },
    normal: { file: 'build/normal.jpg', bytes: (await fs.stat(path.join(BUILD, 'normal.jpg'))).size },
    mask: { file: 'build/mask.png', bytes: (await fs.stat(path.join(BUILD, 'mask.png'))).size }
  },
  dataCounts: { districts: data.cities.length, prefectures: data.prefectures.length, rivers: data.rivers.length, riverLabels: data.riverLabels.length, lakes: data.lakes.length, peaks: data.peaks.length, demTiles: 64, osmTiles: 210, osmLayers: 6 },
  licenseSummary: { usageConfirmed: stationInfo.filter(s => s.usageConfirmed).length, unconfirmed: warnings.length, unconfirmedIds: warnings, checked: stationInfo.filter(s => s.checked).length },
  api: ['stops', 'state', 'pin', 'pickAt', 'freeze', 'setCamera', 'reset', 'labels', 'goto', 'select', 'play', 'setAnim', 'photo', 'setPanelOpen', 'setLayer'],
  stationsDetailed: stationInfo
};
await fs.writeFile(path.join(DIST, 'build-info.json'), JSON.stringify(info, null, 1));
const kb = (n) => (n / 1024).toFixed(0) + ' KB';
console.log('输出', outFile);
console.log('大小', kb(buf.length), '| 应用脚本', kb(Buffer.from(js).length), '| 照片', data.attractions.length, '/ 20 内嵌 base64 JPEG | 未确认许可', warnings.join(',') || '无');
console.log('SHA-256', hash);
console.log('自检通过: 无外链资源 / 无模板省份残留 / 20站顺序一致 / 20张照片唯一内嵌');
