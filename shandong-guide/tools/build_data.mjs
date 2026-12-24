// 汇总景点资料、地理数据、贴图与照片，生成 src/generated/data.js
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const readJson = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
const b64 = (p, mime) => 'data:' + mime + ';base64,' + fs.readFileSync(path.join(ROOT, p)).toString('base64');

// 导览路线（按地理位置串联成环线）
export const ROUTE = [
  'baotu', 'daminghu', 'qianfoshan', 'taishan', 'qufu', 'nishan', 'weishanhu', 'taierzhuang',
  'caozhou', 'guangyue', 'zhoucun', 'qiwenhua', 'badaju', 'taoci', 'qingzhou', 'weifang',
  'yangjiabu', 'huanghekou', 'laoshan', 'beer', 'zhanqiao', 'badaguan', 'xinhaoshan', 'wanpingkou',
  'zhuquan', 'dixiaxiagu', 'mengshan', 'liugongdao', 'chengshantou', 'yangmadao', 'penglai', 'changdao',
];

const all = new Map([...readJson('research/attractions_a.json'), ...readJson('research/attractions_b.json')].map((x) => [x.id, x]));
const photoDir = path.join(ROOT, 'data', 'photos', 'final');
const hasPhoto = (id) => fs.existsSync(path.join(photoDir, id + '.json')) && fs.existsSync(path.join(photoDir, id + '.jpg'));
const sel = (process.env.STOPS || '').split(',').map((s) => s.trim()).filter(Boolean);
// 未取得与地点吻合的实拍照片的景点不收录（宁可剔除，不伪造）
const dropped = ROUTE.filter((id) => !hasPhoto(id));
const ids = sel.length ? sel : ROUTE.filter(hasPhoto);
if (!sel.length && dropped.length) console.log('未收录（无实拍照片）:', dropped.join(', '));
const stops = ids.map((id) => {
  const s = all.get(id);
  if (!s) throw new Error('缺少景点资料: ' + id);
  const { photoQuery, ...rest } = s;
  return { ...rest, lon: +s.lon, lat: +s.lat };
});

const geoRaw = readJson('data/geo/shandong_wgs84.json');
const round = (ring) => ring.map(([lo, la]) => [+lo.toFixed(4), +la.toFixed(4)]);
const roundGeom = (g) => (g.type === 'Polygon'
  ? { type: 'Polygon', coordinates: g.coordinates.map(round) }
  : { type: 'MultiPolygon', coordinates: g.coordinates.map((p) => p.map(round)) });
// 河流、湖泊、山峰与河名标注（tools/build_geo.py 输出）；缺文件时不带这些图层，页面照常可用
const extraPath = path.join(ROOT, 'data', 'geo', 'osm_extra.json');
const extra = fs.existsSync(extraPath) ? JSON.parse(fs.readFileSync(extraPath, 'utf8')) : {};

const geo = {
  bbox: geoRaw.bbox,
  outline: roundGeom(geoRaw.outline),
  cities: geoRaw.cities.map((c) => ({ name: c.name, centroid: c.centroid, geometry: roundGeom(c.geometry) })),
  rivers: extra.rivers || [],
  riverLabels: extra.riverLabels || [],
  lakes: extra.lakes || [],
  peaks: extra.peaks || [],
};

const tex = {
  color: b64('data/tex/color.jpg', 'image/jpeg'),
  height: b64('data/tex/height.png', 'image/png'),
  normal: fs.existsSync(path.join(ROOT, 'data', 'tex', 'normal.jpg')) ? b64('data/tex/normal.jpg', 'image/jpeg') : null,
};

const photos = {};
if (fs.existsSync(photoDir)) {
  for (const s of stops) {
    const meta = path.join(photoDir, s.id + '.json');
    const full = path.join(photoDir, s.id + '.jpg');
    if (!fs.existsSync(meta) || !fs.existsSync(full)) continue;
    const m = JSON.parse(fs.readFileSync(meta, 'utf8'));
    const thumb = path.join(photoDir, s.id + '.thumb.jpg');
    photos[s.id] = {
      full: b64(path.relative(ROOT, full), 'image/jpeg'),
      thumb: fs.existsSync(thumb) ? b64(path.relative(ROOT, thumb), 'image/jpeg') : b64(path.relative(ROOT, full), 'image/jpeg'),
      caption: m.caption || '',
      credit: m.credit || '',
      pageUrl: m.pageUrl || '',
      width: m.width || 0,
      height: m.height || 0,
    };
  }
}

const out = '// 自动生成，请勿手改。运行：node tools/build_data.mjs\n' + 'export const DATA = ' + JSON.stringify({ stops, geo, tex, photos }) + ';\n';
fs.mkdirSync(path.join(ROOT, 'src', 'generated'), { recursive: true });
fs.writeFileSync(path.join(ROOT, 'src', 'generated', 'data.js'), out);
const missing = stops.filter((s) => !photos[s.id]).map((s) => s.id);
console.log('stops', stops.length, '| photos', Object.keys(photos).length, '| missing photos:', missing.join(',') || '无');
console.log('data.js', (fs.statSync(path.join(ROOT, 'src', 'generated', 'data.js')).size / 1048576).toFixed(2), 'MB');
