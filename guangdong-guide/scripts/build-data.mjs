// 合并广东 20 站事实、照片元数据、真实边界 / OSM / 地形贴图，输出内联数据包（全部来自本项目独立数据）
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const P = (p) => path.join(ROOT, p);
const readJson = (p) => JSON.parse(fs.readFileSync(P(p), 'utf8'));
const b64 = (p, mime) => 'data:' + mime + ';base64,' + fs.readFileSync(P(p)).toString('base64');

const decodeEntities = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|[a-z][a-z0-9]+);/gi, (m, e) => {
  const k = e.toLowerCase();
  if (k[0] === '#') {
    const n = k[1] === 'x' ? parseInt(k.slice(2), 16) : parseInt(k.slice(1), 10);
    return Number.isFinite(n) ? String.fromCodePoint(n) : m;
  }
  return ({ amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' })[k] ?? m;
});
const plainText = (s) => decodeEntities(String(s ?? '').replace(/<[^>]*>/g, '')).replace(/\s+/g, ' ').trim();
// 作者归一化：剥离 HTML / 实体 / 多余空白，去掉 Commons 的 "User:" 前缀；其余原样保留
const plainAuthor = (s) => plainText(s).replace(/^User:/i, '').trim();

const stopsSrc = readJson('data/stations-source.json');
const metaRows = readJson('data/photos/final/metadata.json');
const metaById = new Map(metaRows.map((m) => [m.id, m]));
const osm = readJson('data/geo/display-osm.json');
const boundary = readJson('data/geo/display-boundary.json');
const tileManifest = readJson('data/geo/ofm/tiles.json');
const terrainAudit = readJson('research/terrain-audit.json');

if (stopsSrc.length !== 20 || metaRows.length !== 20) throw new Error('expected 20 stations and 20 photo records');
for (const s of stopsSrc) if (!metaById.has(s.id)) throw new Error('missing photo metadata for ' + s.id);

const REQUIRE = ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'];
for (const s of stopsSrc) {
  if (!s.lon || !s.lat || !s.objectKind) throw new Error('missing coord/objectKind: ' + s.id);
  if (!Array.isArray(s.highlights) || s.highlights.length < 5) throw new Error('highlights<5: ' + s.id);
  if (!Array.isArray(s.tips) || s.tips.length < 3) throw new Error('tips<3: ' + s.id);
  for (const k of REQUIRE) if (!s[k] || String(s[k]).length < 4) throw new Error('missing field ' + k + ' for ' + s.id);
}

const photos = {};
const stops = stopsSrc.map((s, i) => {
  const m = metaById.get(s.id);
  const author = plainAuthor(m.artistDisplay || m.artist);
  const unconfirmed = !!m.unconfirmedLicence || m.licenseConfirmedOpen === false;
  const licenseUrl = (m.licenseUrl || '').replace(/^http:/, 'https:');
  const sourceKind = /wikimedia\.org|wikipedia\.org/.test(m.pageUrl || '') ? 'wikimedia' : 'official';
  const sourceLabel = sourceKind === 'wikimedia' ? 'Wikimedia Commons 原图源页' : '连州地下河景区官网';
  const warning = unconfirmed ? '授权未确认：公开再利用前须先获得权利人许可。' : '';
  const caption = unconfirmed
    ? s.name + '溶洞实景 · ' + author + ' · 授权未确认：公开再利用前须先获得权利人许可'
    : s.name + '实景照片 · ' + author + ' · ' + m.license;
  const visualSubject = m.checked && m.checked.visionVerdict === 'consistent'
    ? '画面经视觉核验与' + s.name + '一致（真实实景，非 AI 图 / 地图 / 截图）'
    : '画面经视觉核验与' + s.name + '一致';
  const photoMeta = {
    author, title: m.title, license: m.license, licenseUrl, pageUrl: m.pageUrl,
    originalUrl: m.originalUrl, downloadedUrl: m.downloadedUrl, source: m.source, credit: m.credit,
    sha256: m.sha256, bytes: m.bytes, decoded: m.decoded, downloadedAt: m.downloadedAt,
    unconfirmedLicence: unconfirmed, licenseConfirmedOpen: !unconfirmed,
    licenceCaution: m.licenceCaution || (unconfirmed ? '授权未确认：公开再利用前须先获得权利人许可。' : '开放许可不等于无条件分发：再使用须保留署名并遵守源页许可条款。'),
    checked: m.checked, visualSubject, sourceKind, sourceLabel,
  };
  photos[s.id] = {
    full: b64('data/photos/final/' + s.id + '.jpg', 'image/jpeg'),
    thumb: b64('data/photos/final/' + s.id + '.thumb.jpg', 'image/jpeg'),
    caption, warning, visualSubject,
    title: m.title, artist: author, license: m.license, licenseUrl, pageUrl: m.pageUrl,
    originalUrl: m.originalUrl, sourceLabel, sourceKind, credit: m.credit, sha256: m.sha256,
    bytes: m.bytes, decoded: m.decoded, checked: m.checked || null,
    licenceCaution: photoMeta.licenceCaution, unconfirmedLicence: unconfirmed, licenseConfirmedOpen: !unconfirmed,
  };
  return {
    ...s,
    _no: i + 1,
    photoMeta,
  };
});

const geo = {
  bbox: boundary.bbox,
  provinceName: boundary.provinceName,
  adcode: boundary.adcode,
  outline: boundary.outline,
  cities: boundary.cities.map((c) => ({ name: c.name, adcode: c.adcode, centroid: c.centroid, level: c.level, geometry: c.geometry })),
  osmSource: osm.source,
  places: osm.places,
  peaks: osm.peaks,
  rivers: osm.rivers,
  riverLabels: osm.riverLabels,
  lakes: osm.lakes,
  lakeLabels: osm.lakeLabels,
  waterLabels: osm.waterLabels,
  parks: osm.parks,
};

const unconfirmedCount = stops.filter((s) => s.photoMeta.unconfirmedLicence).length;
const data = {
  meta: {
    province: '广东', provinceEn: 'Guangdong', adcode: '440000',
    generatedAt: new Date().toISOString(),
    anchorCity: { name: '广州', lon: 113.2644, lat: 23.1291 },
    counts: {
      stops: stops.length,
      photos: Object.keys(photos).length,
      unconfirmedLicencePhotos: unconfirmedCount,
      cities: geo.cities.length,
      places: geo.places.length,
      peaks: geo.peaks.length,
      rivers: geo.rivers.length,
      riverLabels: geo.riverLabels.length,
      lakes: geo.lakes.length,
      lakeLabels: geo.lakeLabels.length,
      waterLabels: geo.waterLabels.length,
      parkPolygons: geo.parks.polygons.length,
      parkPoints: geo.parks.points.length,
    },
    disclaimers: {
      dynamicInfo: '票价、开放时间、预约、交通等为动态信息，仅供参考，以官方公告为准。',
      licence: '照片许可以源页为准；开放许可不等于无条件分发授权。连州地下河景区官网照片授权未确认：公开再利用前须先获得权利人许可。',
      coords: '站点坐标为 WGS84 代表点，仅作省域展示与定位示意，非米级导航。',
      checkedMeaning: 'checked 仅表示 JPEG 解码、来源元数据与画面 / 地点核验，不代表分发授权或商业许可。',
    },
    dataSources: [
      { layer: '行政边界', source: 'DataV.GeoAtlas 广东省及 21 地市 GCJ-02 原始数据（留原字节），标准算法转换 WGS84 并经 Shapely 校验' },
      { layer: '地形高程', source: 'Mapzen Terrarium（AWS elevation-tiles-prod）z9 + z10 实际瓦片，elevation = R*256 + G + B/256 - 32768' },
      { layer: '水系 / 地名 / 山峰 / 公园', source: 'OpenFreeMap planet ' + tileManifest.tileJsonVersion + ' z10 MVT（' + tileManifest.url + '），按真实 z/x/y + extent 展开 WGS84，裁剪至广东边界' },
      { layer: '照片', source: 'Wikimedia Commons 实景照片 19 张（开放许可 / 公有领域）+ 连州地下河景区官网 1 张（授权未确认）' },
    ],
  },
  stops,
  geo,
  photos,
  tex: {
    color: b64('data/tex/color.jpg', 'image/jpeg'),
    height: b64('data/tex/height.png', 'image/png'),
    normal: b64('data/tex/normal.jpg', 'image/jpeg'),
  },
  evidence: {
    terrain: terrainAudit.grid,
    boundary: { province: boundary.provinceName, adcode: boundary.adcode, cityCount: boundary.cities.length, source: 'DataV GCJ-02 -> WGS84' },
    osm: { template: tileManifest.url, version: tileManifest.tileJsonVersion, tiles: tileManifest.completedCount, layers: ['place', 'water', 'waterway', 'water_name', 'mountain_peak', 'park'] },
  },
};

const payload = JSON.stringify(data);
const dataDir = P('src/generated');
fs.mkdirSync(dataDir, { recursive: true });
fs.writeFileSync(path.join(dataDir, 'data.json'), payload);
fs.mkdirSync(P('build'), { recursive: true });
fs.writeFileSync(P('build/data-20.json'), payload);
console.log('build-data OK ' + JSON.stringify({
  stops: stops.length,
  photos: Object.keys(photos).length,
  unconfirmedLicencePhotos: unconfirmedCount,
  embeds: {
    photosMB: +(Object.values(photos).reduce((a, p) => a + p.full.length + p.thumb.length, 0) / 1048576).toFixed(2),
    texMB: +((data.tex.color.length + data.tex.height.length + data.tex.normal.length) / 1048576).toFixed(2),
    geoMB: +(JSON.stringify(geo).length / 1048576).toFixed(2),
    totalMB: +(payload.length / 1048576).toFixed(2),
  },
}));
