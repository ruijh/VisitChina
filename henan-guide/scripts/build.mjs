#!/usr/bin/env node
// Build single-file offline HTML: E:\3D地图\henan-guide\dist\henan-3d-travel-map.html
// Inlines: CSS, bundled JS (three + main.js), photo data URIs, geo data (admin boundaries, DEM grid, OSM vectors).
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const p = (...a) => path.join(ROOT, ...a);
const readJSON = f => JSON.parse(fs.readFileSync(f, 'utf8'));
const sha256 = buf => crypto.createHash('sha256').update(buf).digest('hex');
const nowIso = () => new Date().toISOString();

const DIST = p('dist');
fs.mkdirSync(DIST, { recursive: true });
fs.mkdirSync(p('build'), { recursive: true });

// ---------------- 1) stations + photos ----------------
const stationsDoc = readJSON(p('data', 'stations.json'));
const selections = readJSON(p('photos', 'selections.json'));
const manifest = fs.existsSync(p('photos', 'manifest.json')) ? readJSON(p('photos', 'manifest.json')) : { stations: {} };
const finalOrder = selections.finalOrder || stationsDoc.stations.map(s => s.id);
const stById = new Map(stationsDoc.stations.map(s => [s.id, s]));
const missing = [];
for (const id of finalOrder) {
  if (!stById.has(id)) { missing.push(id + ' (not in data/stations.json)'); continue; }
  const m = manifest.stations[id];
  if (!m || !m.chosen) { missing.push(id + ' (no manifest chosen record)'); continue; }
  const webPath = p('photos', id, 'web.jpg');
  if (!fs.existsSync(webPath)) { missing.push(id + ' (photos/' + id + '/web.jpg missing)'); continue; }
  const c = m.chosen;
  if (!c.webFile || !c.webFile.width || c.webFile.width < 400) { missing.push(id + ' (webFile width < 400 or missing)'); }
}
if (missing.length) {
  console.error('BUILD BLOCKED — photos incomplete:');
  for (const x of missing) console.error('  - ' + x);
  process.exit(2);
}

function buildPhoto(id) {
  const m = manifest.stations[id];
  const c = m.chosen;
  const webPath = p('photos', id, 'web.jpg');
  const buf = fs.readFileSync(webPath);
  const webSha = sha256(buf);
  const dataUri = 'data:image/jpeg;base64,' + buf.toString('base64');
  const isCommonsListed = typeof c.licenseStatus === 'string' && c.licenseStatus.startsWith('commons-listed-open-license') && !!c.licenseShort;
  const licenseStatus = isCommonsListed ? 'open-confirmed' : (c.licenseStatus || 'unconfirmed');
  let licenseWarning = null;
  if (!isCommonsListed) licenseWarning = c.licenseWarning || '授权未确认：公开再利用前须先获得权利人许可';
  else if (c.licenseWarning) licenseWarning = c.licenseWarning;
  const licenseNote = isCommonsListed
    ? '许可信息转录自 Wikimedia Commons 文件页（' + c.licenseShort + '）。本项目的核验仅代表画面、地点与元数据一致，不等于公开分发授权或权利人许可；公开再利用前请复核 Commons 文件页，署名作者并遵守许可条款。'
    : (c.licenseNote || '该图片的授权状态未在 Commons 文件页得到确认，公开再利用前须先获得权利人许可。');
  // checked note: only claim what was actually recorded
  let checkedNote = '';
  if (c.checked === true) {
    const vc = c.visualCheck || {};
    const mc = c.metadataCheck || {};
    const parts = [];
    if (vc.notes) parts.push(vc.notes);
    if (mc.notes) parts.push(mc.notes);
    checkedNote = parts.join('；') || '画面、地点与元数据核验通过（' + (c.checkedAt || c.sourceStoredAt || '审计期间') + '）';
  }
  // sourceNote: how the pixels were retrieved
  const sf = c.sourceFile || {};
  const wf = c.webFile || {};
  const srcBits = [];
  const originalAttempt = (c.sourceRetrieval && Array.isArray(c.sourceRetrieval.attemptsLog))
    ? c.sourceRetrieval.attemptsLog.find(a => a.kind === 'original') : null;
  if (originalAttempt && originalAttempt.ok) {
    srcBits.push('下载 Wikimedia Commons 原图（' + (c.originalWidth || '?') + '×' + (c.originalHeight || '?') + '）');
  } else {
    srcBits.push('下载 Wikimedia 1920px rendition（原图 ' + (c.originalWidth || '?') + '×' + (c.originalHeight || '?') + ' 未取，upload.wikimedia.org 在审计期间返回 HTTP 429）');
  }
  srcBits.push('源文件 ' + (sf.width || '?') + '×' + (sf.height || '?') + ' / ' + (sf.bytes || 0) + ' B / sha256 ' + (sf.sha256 || '').slice(0, 16) + '…');
  srcBits.push('页面内嵌 web.jpg ' + (wf.width || '?') + '×' + (wf.height || '?') + ' / ' + buf.length + ' B / sha256 ' + webSha.slice(0, 16) + '…');
  srcBits.push('落盘时间 ' + (c.sourceStoredAt || '未知'));
  const sourceNote = srcBits.join('；');
  return {
    dataUri,
    mime: 'image/jpeg',
    width: wf.width,
    height: wf.height,
    bytes: buf.length,
    webSha256: webSha,
    title: c.title || '',
    fileName: c.fileName || '',
    artist: c.artist || '未注明',
    credit: c.credit || '',
    licenseShort: c.licenseShort || '许可未确认',
    licenseUrl: c.licenseUrl || '',
    licenseStatus,
    licenseWarning,
    licenseNote,
    descriptionUrl: c.descriptionUrl || '',
    originalUrl: c.originalUrl || '',
    originalWidth: c.originalWidth || null,
    originalHeight: c.originalHeight || null,
    originalSha1FromApi: c.originalSha1FromApi || null,
    renditionUrlUsed: c.renditionUrlUsed || '',
    sourceFileSha256: sf.sha256 || '',
    sourceFileBytes: sf.bytes || null,
    checked: c.checked === true,
    checkedAt: c.checkedAt || null,
    checkedNote: checkedNote || '未完成视觉核验',
    visualCheck: c.visualCheck || null,
    metadataCheck: c.metadataCheck || null,
    sourceNote,
    description: c.description || '',
    dateTimeOriginal: c.dateTimeOriginal || '',
    retrievedAt: (c.sourceRetrieval && c.sourceRetrieval.attemptsLog && (c.sourceRetrieval.attemptsLog.find(a => a.ok) || {}).downloadedAt) || c.sourceStoredAt || ''
  };
}

const stations = finalOrder.map((id, idx) => {
  const s = stById.get(id);
  // guarantee: all six practical fields carry the "参考 / 以官方当日公告为准" wording
  const prac = {};
  for (const k of ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration']) {
    let val = s.practical && s.practical[k] != null ? String(s.practical[k]) : '';
    if (val && !/参考|官方/.test(val)) val = '参考：' + val.replace(/。$/, '') + '（以景区官方当日公告为准）。';
    prac[k] = val;
  }
  return {
    id: s.id,
    order: idx + 1,
    name: s.name,
    subtitle: s.subtitle || '',
    kindShort: s.kindShort || '',
    city: s.city || '',
    district: s.district || '',
    lon: s.lon,
    lat: s.lat,
    elevM: s.elevM,
    objectKind: s.objectKind || '',
    objectKindNote: s.objectKindNote || '',
    precision: s.precision || '',
    coordSource: s.coordSource || '',
    coordNotes: s.coordNotes || '',
    tags: s.tags || [],
    summary: s.summary || '',
    highlights: s.highlights || [],
    tips: s.tips || [],
    practical: prac,
    facts: s.facts || [],
    sources: s.sources || [],
    photo: buildPhoto(id)
  };
});

// ---------------- 2) geo ----------------
const geoWeb = readJSON(p('data', 'web', 'geo-web.json'));
const demMeta = readJSON(p('data', 'geo', 'dem', 'henan-dem-grid.json'));
const demBuf = fs.readFileSync(p('data', 'geo', 'dem', 'henan-dem-grid.bin'));
if (demBuf.byteLength !== demMeta.gridWidth * demMeta.gridHeight * 2) {
  throw new Error('DEM grid size mismatch: ' + demBuf.byteLength + ' vs ' + (demMeta.gridWidth * demMeta.gridHeight * 2));
}
const terrain = {
  w: demMeta.gridWidth,
  h: demMeta.gridHeight,
  z: demMeta.z,
  bbox: demMeta.bbox,
  elevationUnit: demMeta.elevationUnit,
  source: demMeta.source,
  decodedWith: demMeta.decodedWith,
  gridB64: demBuf.toString('base64'),
  gridSha256: sha256(demBuf),
  bytes: demBuf.byteLength
};
const osmDoc = readJSON(p('data', 'geo', 'osm', 'henan-osm.json'));
const osm = { meta: osmDoc.meta, water: osmDoc.water, waterway: osmDoc.waterway, park: osmDoc.park };

const notices = [
  '站点坐标为 WGS-84 代表点（经 OpenStreetMap Nominatim 地理编码）；大型景区、山岳与遗址使用范围/主入口级代表点，不是精确入口坐标，不用于导航。',
  '门票、预约、开放时间、交通、最佳季节与建议时长均为参考资料，出行前请以景区/官方当日公告为准。',
  '照片来自 Wikimedia Commons，作者与许可按文件页转录；核验（checked）仅表示画面、地点与元数据一致性，不等于授权确认或公开分发许可。未确认授权的图片在本页与数据中均标注“授权未确认：公开再利用前须先获得权利人许可”。',
  '行政边界：DataV.GeoAtlas（原始 GCJ-02 保留原字节），派生 WGS-84 经迭代逆变换并与原始几何做残差校验；河南省面积约 165 631 km²。',
  '高程：Mapzen/AWS Terrain Tiles（Terrarium, z10）342 块独立瓦片解码为 int16 网格，源瓦片 343 个孤立负值像素已用 5×5 邻域中值清洗并记录。',
  '水系、公园、山峰与地名：OpenFreeMap planet（z10 MVT，WGS-84）裁剪到河南省界；页面不含任何手写假水系/假地名。',
  '本文件为单文件离线交付：全部 JS、CSS、图片与地理数据均已内联，页面运行时不发起任何外部 HTTP/HTTPS 请求。'
];

const data = {
  meta: {
    title: '河南 · 3D 旅行地图',
    province: '河南省',
    generatedAt: nowIso(),
    stationCount: stations.length,
    order: finalOrder,
    coordinateSystem: 'WGS-84',
    attribution: {
      boundary: 'DataV.GeoAtlas (GCJ-02 → WGS-84 派生)',
      dem: demMeta.source,
      osm: 'OpenFreeMap planet (© OpenMapTiles, © OpenStreetMap contributors)',
      photos: 'Wikimedia Commons（逐站记录作者/来源页/许可）'
    },
    geoCounts: {
      provincePolygons: geoWeb.province.polygons.length,
      cities: geoWeb.cities.length,
      osmWater: osm.water.length,
      osmWaterway: osm.waterway.length,
      osmPark: osm.park.length,
      osmPlace: (osm.meta.place || []).length,
      osmPeaks: (osm.meta.peak || []).length,
      osmWaterName: (osm.meta.waterName || []).length,
      demGrid: terrain.w + 'x' + terrain.h
    }
  },
  notices,
  stations,
  geo: { geoWeb, terrain, osm }
};

// ---------------- 3) CSS + JS ----------------
const css = fs.readFileSync(p('src', 'style.css'), 'utf8');
if (css.includes('</style')) throw new Error('style.css contains </style');
const bundle = await build({
  entryPoints: [p('src', 'main.js')],
  bundle: true,
  minify: true,
  format: 'iife',
  target: ['es2020', 'chrome100'],
  platform: 'browser',
  write: false,
  legalComments: 'none',
  logLevel: 'warning'
});
let js = bundle.outputFiles[0].text;
if (js.includes('</script')) throw new Error('bundled JS contains </script; needs escaping strategy');
if (js.includes('/*__DATA__*/')) throw new Error('bundled JS contains template placeholder marker');

let json = JSON.stringify(data);
json = json.replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
const dataScript = 'window.__HENAN_DATA__=' + json + ';';

let tpl = fs.readFileSync(p('src', 'index.template.html'), 'utf8');
for (const mark of ['/*__CSS__*/', '/*__DATA__*/', '/*__JS__*/']) {
  if (!tpl.includes(mark)) throw new Error('template missing placeholder ' + mark);
}
tpl = tpl.split('/*__CSS__*/').join(css).split('/*__DATA__*/').join(dataScript).split('/*__JS__*/').join(js);
const outFile = p('dist', 'henan-3d-travel-map.html');
fs.writeFileSync(outFile, tpl, 'utf8');
const htmlBuf = fs.readFileSync(outFile);
const htmlSha = sha256(htmlBuf);

// ---------------- 4) build info ----------------
const unconfirmed = stations.filter(s => s.photo.licenseStatus !== 'open-confirmed').map(s => s.id);
const unchecked = stations.filter(s => !s.photo.checked).map(s => s.id);
const info = {
  generatedAt: nowIso(),
  html: 'dist/henan-3d-travel-map.html',
  htmlBytes: htmlBuf.byteLength,
  htmlSha256: htmlSha,
  jsBundleBytes: Buffer.byteLength(js, 'utf8'),
  cssBytes: Buffer.byteLength(css, 'utf8'),
  dataJsonBytes: Buffer.byteLength(dataScript, 'utf8'),
  stationCount: stations.length,
  stationOrder: stations.map(s => ({ order: s.order, id: s.id, name: s.name, city: s.city, photo: s.photo.fileName, width: s.photo.width, height: s.photo.height, bytes: s.photo.bytes, license: s.photo.licenseShort, licenseStatus: s.photo.licenseStatus, checked: s.photo.checked })),
  unconfirmedLicenseStations: unconfirmed,
  uncheckedPhotoStations: unchecked,
  geoCounts: data.meta.geoCounts,
  noticesCount: notices.length,
  checks: { all20Stations: stations.length === 20, allPhotosChecked: unchecked.length === 0, allPhotosDecodeWidth: stations.every(s => s.photo.width >= 400 && s.photo.height > 0) }
};
fs.writeFileSync(p('dist', 'build-info.json'), JSON.stringify(info, null, 1), 'utf8');
fs.writeFileSync(p('build', 'data.json'), JSON.stringify({ meta: data.meta, notices: data.notices, stations: stations.map(s => ({ ...s, photo: { ...s.photo, dataUri: undefined } })), geoSummary: { geoWeb: { center: geoWeb.center, provincePolygons: geoWeb.province.polygons.length, cities: geoWeb.cities.map(c => c.name) }, terrain: { ...terrain, gridB64: undefined }, osm: { meta: { generatedAt: osm.meta.generatedAt, crs: osm.meta.crs, source: osm.meta.source, counts: { place: (osm.meta.place || []).length, placeExtra: (osm.meta.placeExtra || []).length, waterName: (osm.meta.waterName || []).length, peak: (osm.meta.peak || []).length } }, counts: { water: osm.water.length, waterway: osm.waterway.length, park: osm.park.length } } } }, null, 1), 'utf8');

if (process.env.STRICT === '1' && (unchecked.length || unconfirmed.length)) {
  console.error('STRICT build failed: unchecked=' + JSON.stringify(unchecked) + ' unconfirmed=' + JSON.stringify(unconfirmed));
  process.exit(3);
}
console.log(JSON.stringify({ ok: true, html: outFile, bytes: htmlBuf.byteLength, sha256: htmlSha, stations: stations.length, unchecked: unchecked.length, unconfirmed: unconfirmed.length, jsBytes: info.jsBundleBytes, dataBytes: info.dataJsonBytes }, null, 1));
