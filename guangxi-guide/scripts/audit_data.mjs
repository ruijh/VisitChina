// 广西 3D 旅行地图 —— 数据与单文件产物自检审计（不替代真实 Chrome 验收）
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BUILD = path.join(ROOT, 'build');
const DIST = path.join(ROOT, 'dist');
const VERIFY = path.join(ROOT, 'verify');
const HTML_PATH = path.join(DIST, 'guangxi-3d-travel-map.html');
const LICENSE_WARN = '未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）';
const PRAC_KEYS = ['ticket', 'booking', 'hours', 'transport', 'bestSeason', 'duration'];

const data = JSON.parse(await fs.readFile(path.join(BUILD, 'data.json'), 'utf8'));
const info = JSON.parse(await fs.readFile(path.join(DIST, 'build-info.json'), 'utf8'));
const boundary = JSON.parse(await fs.readFile(path.join(ROOT, 'data', 'geo', 'boundary_wgs84.json'), 'utf8'));
const html = await fs.readFile(HTML_PATH, 'utf8');
const htmlBuf = await fs.readFile(HTML_PATH);
const sha = crypto.createHash('sha256').update(htmlBuf).digest('hex');

const checks = [];
const add = (id, ok, detail) => checks.push({ id, ok: !!ok, detail: String(detail) });

// 省域多边形（含洞）点在多边形内判断
function ringContains(ring, x, y) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i][0], yi = ring[i][1], xj = ring[j][0], yj = ring[j][1];
    if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) inside = !inside;
  }
  return inside;
}
function geomContains(geom, x, y) {
  const polys = geom.type === 'MultiPolygon' ? geom.coordinates : [geom.coordinates];
  for (const poly of polys) {
    if (!ringContains(poly[0], x, y)) continue;
    let inHole = false;
    for (let k = 1; k < poly.length; k++) if (ringContains(poly[k], x, y)) inHole = true;
    if (!inHole) return true;
  }
  return false;
}
function ringDist(ring, x, y) {
  let min = Infinity;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const ax = ring[j][0], ay = ring[j][1], bx = ring[i][0], by = ring[i][1];
    const dx = bx - ax, dy = by - ay;
    const l2 = dx * dx + dy * dy;
    let t = l2 ? ((x - ax) * dx + (y - ay) * dy) / l2 : 0;
    t = Math.max(0, Math.min(1, t));
    const d = Math.hypot(x - (ax + t * dx), y - (ay + t * dy));
    if (d < min) min = d;
  }
  return min;
}
function nearProvince(geom, x, y, tol) {
  if (geomContains(geom, x, y)) return true;
  const polys = geom.type === 'MultiPolygon' ? geom.coordinates : [geom.coordinates];
  for (const poly of polys) for (const ring of poly) if (ringDist(ring, x, y) <= tol) return true;
  return false;
}
function jpegSize(buf) {
  if (!(buf[0] === 0xff && buf[1] === 0xd8)) return null;
  let i = 2;
  while (i + 9 < buf.length) {
    if (buf[i] !== 0xff) { i++; continue; }
    const m = buf[i + 1];
    if (m >= 0xc0 && m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(m)) {
      return { h: buf.readUInt16BE(i + 5), w: buf.readUInt16BE(i + 7) };
    }
    const len = buf.readUInt16BE(i + 2);
    i += 2 + len;
  }
  return null;
}

// 1. 站点数量与顺序
const A = data.attractions || [];
const ids = A.map(a => a.id);
add('stations_20', A.length === 20 && new Set(ids).size === 20, 'attractions=' + A.length + ' unique=' + new Set(ids).size);
add('order_permutation', Array.isArray(data.order) && data.order.length === 20 && new Set(data.order).size === 20 && data.order.every(id => ids.includes(id)), 'order=' + (data.order || []).length);
add('tiers_valid', A.every(a => data.tiers && data.tiers[a.tier] && data.tiers[a.tier].color), 'tiers=' + Object.keys(data.tiers || {}).join(',') + ' counts=' + JSON.stringify(Object.fromEntries(Object.keys(data.tiers || {}).map(k => [k, A.filter(a => a.tier === k).length]))));

// 2. 内容最小集
const contentBad = [];
for (const a of A) {
  const miss = PRAC_KEYS.filter(k => !a.practical || !String(a.practical[k] || '').trim());
  if (!Array.isArray(a.highlights) || a.highlights.length < 5) miss.push('highlights<' + (a.highlights || []).length);
  if (!Array.isArray(a.tips) || a.tips.length < 3) miss.push('tips<' + (a.tips || []).length);
  for (const k of ['name', 'city', 'summary', 'objectKind', 'coordSource', 'coordNotes', 'booking', 'level']) if (!String(a[k] || '').trim()) miss.push(k);
  if (miss.length) contentBad.push(a.id + ':' + miss.join('/'));
}
add('content_minimums', contentBad.length === 0, contentBad.length ? contentBad.join('; ') : '20 站均满足 看点>=5 / 贴士>=3 / 六项实用字段 / 代表点类型 / 坐标来源');
const officialBad = [];
for (const a of A) for (const k of PRAC_KEYS) if (!/以官方|官方当日|官方公告|官方公布|官方发布|官方渠道|官网|官方平台|以.*官方/.test(String(a.practical[k] || ''))) officialBad.push(a.id + '.' + k);
add('practical_official_disclaimer', officialBad.length === 0, officialBad.length ? officialBad.join('; ') : '六项实用字段均含官方公告口径');
const srcBad = [];
for (const a of A) {
  if (!Array.isArray(a.sources) || !a.sources.length) { srcBad.push(a.id + ':empty'); continue; }
  if (a.sources.some(u => !/^https?:\/\//.test(u))) srcBad.push(a.id + ':non-http');
  if (!/^https?:\/\//.test(String(a.coordSource || ''))) srcBad.push(a.id + ':coordSource=' + a.coordSource);
}
add('sources_http', srcBad.length === 0, srcBad.length ? srcBad.join('; ') : '20 站 sources 与 coordSource 均为 http(s) 来源');

// 3. 坐标与代表点
const coordBad = [];
for (const a of A) {
  if (!Number.isFinite(a.lat) || !Number.isFinite(a.lng)) coordBad.push(a.id + ':nan');
  else if (!nearProvince(boundary.province.geometry, a.lng, a.lat, 0.02)) coordBad.push(a.id + ':outside');
  if (!/非|代表点|核心|附近|本体/.test(String(a.objectKind || ''))) coordBad.push(a.id + ':objectKind弱');
}
add('coords_in_province', coordBad.length === 0, coordBad.length ? coordBad.join('; ') : '20 站代表点均在广西 WGS84 省域多边形内或边界 0.02° 容差内（德天瀑布位于中越边境线），objectKind 均声明代表点口径');

// 4. 照片文件、尺寸与内嵌
const photoBad = [];
const embedded = (html.match(/data:image\/jpeg;base64,/g) || []).length;
const embeddedPng = (html.match(/data:image\/png;base64,/g) || []).length;
let photoFiles = 0;
for (const a of A) {
  const ph = a.photo || {};
  if (!ph.file || !/^photos\/[^/\\]+\.jpg$/i.test(ph.file)) { photoBad.push(a.id + ':file'); continue; }
  if (!ph.checkedScope || !ph.checkedScope.trim()) photoBad.push(a.id + ':checkedScope');
  if (!ph.title || !ph.artist || !ph.license) photoBad.push(a.id + ':meta');
  if (!String(ph.page || '').startsWith('http')) photoBad.push(a.id + ':page');
  try {
    const buf = await fs.readFile(path.join(BUILD, 'photos', path.basename(ph.file)));
    const sz = jpegSize(buf);
    if (!sz) photoBad.push(a.id + ':notjpeg');
    else if (sz.w < 400 || sz.h < 400) photoBad.push(a.id + ':' + sz.w + 'x' + sz.h);
    else if (!html.includes(buf.toString('base64'))) photoBad.push(a.id + ':not-embedded');
    else photoFiles++;
  } catch (e) { photoBad.push(a.id + ':missing'); }
}
add('photo_files_jpeg', photoBad.length === 0 && photoFiles === 20, photoBad.length ? photoBad.join('; ') : 'build/photos 20 张 JPEG，实际尺寸均 >= 400px 且逐张 base64 已内嵌到单文件 HTML');
add('embedded_photos', embedded === 22 && embeddedPng === 1, 'JPEG data URL=' + embedded + '（20 照片 + terrain + normal），PNG data URL=' + embeddedPng + '（mask）');

// 5. 许可状态与警示
const unconf = A.filter(a => a.photo && (a.photo.licenseStatus === 'unconfirmed' || a.photo.licenseUnconfirmed === true || a.photo.usageConfirmed === false));
const confOk = A.filter(a => !unconf.includes(a));
const confBad = confOk.filter(a => !(a.photo.checked === true && a.photo.usageConfirmed === true && a.photo.licenseStatus === 'confirmed-open' && a.photo.licenseUnconfirmed === false && !a.photo.licenseWarning));
add('license_confirmed_19', confBad.length === 0 && confOk.length === 19, '已确认开放许可 ' + confOk.length + ' 站' + (confBad.length ? '；异常：' + confBad.map(a => a.id).join(',') : ''));
const beihai = A.find(a => a.id === 'beihai_silver');
const bh = beihai && beihai.photo || {};
add('license_unconfirmed_beihai_silver', !!beihai && bh.licenseStatus === 'unconfirmed' && bh.usageConfirmed === false && bh.checked === false && bh.licenseUnconfirmed === true && bh.licenseWarning === LICENSE_WARN,
  beihai ? 'status=' + bh.licenseStatus + ' usageConfirmed=' + bh.usageConfirmed + ' checked=' + bh.checked + ' warning=' + JSON.stringify(bh.licenseWarning) : 'missing');
add('license_warning_in_html', html.includes('未确认开放许可') && html.includes('公开再利用须获得权利人许可') && html.includes(LICENSE_WARN), 'HTML 内置确切未确认许可警示文案（数据 + 详情图注 + 目录标记 + credits）');
const scopeInfo = ['dashiwei', 'bama_panyang'].map(id => { const a = A.find(x => x.id === id); return id + ': ' + String(a && a.photo && a.photo.checkedScope || '').slice(0, 80); }).join(' | ');
add('scope_notes_special_stations', !!['dashiwei', 'bama_panyang'].every(id => { const a = A.find(x => x.id === id); return a && a.photo && a.photo.checkedScope && a.photo.checkedScope.trim().length > 5; }), scopeInfo);

// 6. 动态信息与页面警示
add('dynamic_disclaimer_in_html', html.includes('以官方当日公告为准') && html.includes('动态信息提示'), 'HTML 含「以官方当日公告为准」动态信息提示');
const allNamesInHtml = A.every(a => html.includes(a.name) && html.includes(a.id));
add('all_stations_in_html', allNamesInHtml, '20 站名称与 id 均出现在构建产物');

// 7. 地理数据真实性与来源
const cr = data.credits || {};
add('geo_provenance_credits', /DataV/.test(cr.boundary || '') && /广西/.test(cr.boundary || '') && /Mapzen/.test(cr.dem || '') && /120/.test(cr.dem || '') && /OpenStreetMap/.test(cr.water || '') && /OpenFreeMap/.test(cr.water || '') && /437/.test(cr.water || ''), 'credits: boundary/dem/water 均标注真实来源与瓦片数');
const g = data.grid || {};
const heightBytes = g.heights ? Buffer.from(g.heights, 'base64').length : 0;
add('grid_heights_integrity', g.nx > 0 && g.ny > 0 && heightBytes === g.nx * g.ny * 2 && g.hmax > 1000, 'grid ' + g.nx + 'x' + g.ny + ' step=' + g.step + ' heights=' + heightBytes + 'B hmax=' + (g.hmax || 0).toFixed(1) + 'm relief=' + data.relief);
const bbox = data.bbox || {};
const insideBBox = A.every(a => a.lng >= bbox.lng0 && a.lng <= bbox.lng1 && a.lat >= bbox.lat0 && a.lat <= bbox.lat1);
add('bbox_covers_stations', insideBBox && bbox.lng0 >= 104 && bbox.lng1 <= 112.5 && bbox.lat0 >= 20.5 && bbox.lat1 <= 26.7, 'bbox ' + JSON.stringify(bbox));
add('vector_layers', Array.isArray(data.province) && data.province.length >= 3 && data.prefectures.length === 14 && data.rivers.length >= 100 && data.riverLabels.length >= 10 && data.lakes.length >= 15 && data.peaks.length >= 10 && data.cities.filter(c => c.level === 1).length === 14 && data.cities.filter(c => c.level === 2).length >= 30,
  'province rings=' + data.province.length + ' prefectures=' + data.prefectures.length + ' rivers=' + data.rivers.length + ' riverLabels=' + data.riverLabels.length + ' lakes=' + data.lakes.length + ' peaks=' + data.peaks.length + ' cities=' + data.cities.length + '（地级 ' + data.cities.filter(c => c.level === 1).length + '）');
const badLayer = data.cities.filter(c => !nearProvince(boundary.province.geometry, c.lng, c.lat, 0.03)).map(c => 'city:' + c.name).concat(data.peaks.filter(p => !nearProvince(boundary.province.geometry, p.lng, p.lat, 0.03)).map(p => 'peak:' + p.name), data.lakes.filter(l => l.area > 0 && !nearProvince(boundary.province.geometry, l.lng, l.lat, 0.03)).map(l => 'lake:' + l.name));
add('layer_points_in_province', badLayer.length === 0, badLayer.length ? badLayer.join('; ') : 'cities/peaks/lakes 坐标均在省域内或边界 0.03° 容差内');

// 8. 单文件离线与 iframe
const runtimeTagHttp = (html.match(/<(script|link|img|iframe|source|video|audio)\b[^>]*\b(src|href)\s*=\s*["']https?:/gi) || []).length;
const cssHttp = (html.match(/@import\s+(?:url\()?\s*["']?https?:/gi) || []).length + (html.match(/url\(\s*["']?https?:\/\//gi) || []).length;
const fetchCalls = (html.match(/\bfetch\s*\(/g) || []).length;
const xhrRefs = (html.match(/XMLHttpRequest/g) || []).length;
const beaconRefs = (html.match(/sendBeacon|importScripts|new WebSocket|EventSource/g) || []).length;
const hosts = {};
for (const m of html.matchAll(/https?:\/\/[^\s"'<>)\\]+/g)) {
  try { const h = new URL(m[0]).host; hosts[h] = (hosts[h] || 0) + 1; } catch (e) { hosts['?'] = (hosts['?'] || 0) + 1; }
}
const allowedLinkHosts = /^(commons\.wikimedia\.org|zh\.wikipedia\.org|www\.wikimedia\.org|creativecommons\.org|web\.archive\.org|www\.openstreetmap\.org|nominatim\.openstreetmap\.org|tiles\.openfreemap\.org|s3\.amazonaws\.com|geo\.datav\.aliyun\.com|upload\.wikimedia\.org|www\.w3\.org|(?:[a-z0-9-]+\.)+gov\.cn)$/;
const unknownHosts = Object.keys(hosts).filter(h => !allowedLinkHosts.test(h));
add('offline_no_external_runtime', runtimeTagHttp === 0 && cssHttp === 0 && fetchCalls === 0 && xhrRefs === 0 && beaconRefs === 0 && unknownHosts.length === 0,
  '外链资源标签=' + runtimeTagHttp + ' CSS http=' + cssHttp + ' fetch()=' + fetchCalls + ' XHR=' + xhrRefs + ' 其它网络 API=' + beaconRefs + '；文本链接域名=' + Object.keys(hosts).join(',') + (unknownHosts.length ? '；未知域名=' + unknownHosts.join(',') : '；全部 http(s) 仅为数据中的来源/许可文本链接，非运行时资源加载'));
const frameBust = (html.match(/window\.top|top\.location|self\.top|frameElement|X-Frame-Options|x-frame-options/gi) || []).length;
add('iframe_embeddable', frameBust === 0 && /<meta name="viewport"/.test(html), '无 frame-busting / X-Frame-Options，含 viewport meta');

// 9. 验收接口与产物一致性
const apiTokens = ['__guangxiMap', '__GUANGXI_DATA__', 'pickAt', 'freeze', 'setCamera', 'setAnim', 'pin(', 'labels(', 'state(', 'stops', 'reset'];
const missApi = apiTokens.filter(t => !html.includes(t));
add('acceptance_api_surface', missApi.length === 0, missApi.length ? '缺少: ' + missApi.join(',') : 'HTML 含 ' + apiTokens.join(','));
const reused = ['安徽', 'anhui', 'Anhui', 'ANHUI', '江苏', 'jiangsu', 'Jiangsu', '湖北', 'hubei', 'Hubei', 'anhui-guide', 'jiangsu-guide'];
const leaks = reused.filter(t => html.includes(t));
add('no_other_province_leak', leaks.length === 0, leaks.length ? '残留字样: ' + leaks.join(',') : '构建产物无其它省份字样/数据残留');
add('html_sha256_matches_build_info', info.sha256 === sha && info.bytes === htmlBuf.length, 'sha256=' + sha + ' bytes=' + htmlBuf.length + ' build-info=' + (info.sha256 === sha ? '一致' : '不一致'));
add('build_info_lists_order', Array.isArray(info.order) && info.order.length === 20 && info.photos === 20 && Array.isArray(info.unconfirmedLicense) && info.unconfirmedLicense.join(',') === 'beihai_silver', 'build-info order=20 photos=' + info.photos + ' unconfirmed=' + JSON.stringify(info.unconfirmedLicense));

const failed = checks.filter(c => !c.ok);
await fs.mkdir(VERIFY, { recursive: true });
const report = {
  generatedAt: new Date().toISOString(),
  scope: '数据与构建产物静态自检（不含真实 Chrome 交互验证）',
  html: { path: 'dist/guangxi-3d-travel-map.html', sha256: sha, bytes: htmlBuf.length },
  summary: { total: checks.length, passed: checks.length - failed.length, failed: failed.length, pass: failed.length === 0 },
  checks
};
await fs.writeFile(path.join(VERIFY, 'data-audit.json'), JSON.stringify(report, null, 2) + '\n', 'utf8');
console.log('审计检查 ' + checks.length + ' 项，通过 ' + (checks.length - failed.length) + '，失败 ' + failed.length);
for (const c of failed) console.log('  [FAIL] ' + c.id + ' :: ' + c.detail);
if (failed.length === 0) {
  for (const c of checks) console.log('  [ok] ' + c.id + ' :: ' + c.detail.slice(0, 150));
}
console.log('HTML sha256 ' + sha + ' | ' + htmlBuf.length + ' bytes');
process.exit(failed.length ? 1 : 0);
