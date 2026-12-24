import fs from "node:fs";
import fsp from "node:fs/promises";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
import sharp from "sharp";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const P = (...p) => path.join(ROOT, ...p);
const readJSON = (rel) => JSON.parse(fs.readFileSync(P(rel), "utf8"));
const sha256 = (buf) => crypto.createHash("sha256").update(buf).digest("hex");
const WARN = "授权未确认：公开再利用前须先获得权利人许可。本图仅用于地点示意，页面与数据保留来源记录。";
const UNAUTH = ["qinhu", "redcrown", "xiangwang"].sort();
const PRACTICAL_KEYS = ["ticket", "booking", "hours", "transport", "bestSeason", "duration"];

const audit = { generatedAt: new Date().toISOString(), province: "jiangsu", issues: [], checks: {}, pass: false };
const issue = (m) => { audit.issues.push(m); console.error("AUDIT ISSUE", m); };

const data = readJSON("build/data.json");
const attractionsCfg = readJSON("data/attractions.json");
const coords = readJSON("research/coords.json");
const facts = readJSON("research/facts.json");
const selected = readJSON("photos/selected.json");
const bReport = readJSON("data/geo/boundary-report.json");
const bWgs = readJSON("data/geo/boundary_wgs84.json");
const datavManifest = readJSON("data/geo/datav/download-manifest.json");
const demMeta = readJSON("data/dem/tiles.json");
const osmMeta = readJSON("data/geo/osm/tiles.json");
const osmTj = readJSON("data/geo/osm/tilejson.json");
const osmDecode = readJSON("data/geo/osm/decode-summary.json");
const osmClip = readJSON("data/geo/osm/clip-report.json");

// ---------------- A. 20 站内容 ----------------
const ids = data.attractions.map((a) => a.id);
const order = data.order;
audit.checks.stations = { count: data.attractions.length, uniqueIds: new Set(ids).size, orderCount: order.length, orderMatchesConfig: JSON.stringify(order) === JSON.stringify(attractionsCfg.order), allOrderKnown: order.every((id) => ids.includes(id)) };
if (data.attractions.length !== 20 || new Set(ids).size !== 20) issue("站点数或唯一性不符");
if (!audit.checks.stations.orderMatchesConfig || !audit.checks.stations.allOrderKnown) issue("站点顺序与配置不一致");
const coordById = new Map(coords.map((c) => [c.id, c]));
const factItems = facts.items ?? facts;
const factById = new Map((Array.isArray(factItems) ? factItems : Object.values(factItems)).map((f) => [f.id, f]));
const contentProblems = [];
audit.checks.content = {};
for (const a of data.attractions) {
  const c = coordById.get(a.id);
  const f = factById.get(a.id);
  if (!c) contentProblems.push(a.id + ":coord-missing");
  if (!f) contentProblems.push(a.id + ":fact-missing");
  if (f) {
    if (JSON.stringify(f.highlights) !== JSON.stringify(a.highlights) || f.highlights.length < 5) contentProblems.push(a.id + ":highlights");
    if (JSON.stringify(f.tips) !== JSON.stringify(a.tips) || f.tips.length < 3) contentProblems.push(a.id + ":tips");
    for (const k of PRACTICAL_KEYS) if (f[k] !== a.practical[k] || !a.practical[k]) contentProblems.push(a.id + ":practical." + k);
  }
  if (c) {
    if (Math.abs(c.lat - a.lat) > 1e-9 || Math.abs(c.lng - a.lng) > 1e-9) contentProblems.push(a.id + ":coord-mismatch");
    for (const k of ["objectKind", "coordSource", "coordNotes", "coordAccuracy"]) if (!a[k] || c[k] !== a[k]) contentProblems.push(a.id + ":" + k);
  }
  for (const k of ["name", "tier", "city", "county", "level", "summary"]) if (!a[k]) contentProblems.push(a.id + ":missing-" + k);
  if (!/^https?:\/\//.test(a.coordSource || "")) contentProblems.push(a.id + ":coordSource-url");
  if (a.highlights.length < 5 || a.tips.length < 3) contentProblems.push(a.id + ":count");
  if (!JSON.stringify(a.practical).includes("官方")) contentProblems.push(a.id + ":no-official-note");
  if (!(a.sources || []).length) contentProblems.push(a.id + ":no-sources");
}
audit.checks.content = {
  allFactsMatch: contentProblems.length === 0,
  problems: contentProblems,
  highlightCounts: data.attractions.map((a) => a.highlights.length),
  tipCounts: data.attractions.map((a) => a.tips.length),
  practicalKeysAll: data.attractions.every((a) => PRACTICAL_KEYS.every((k) => typeof a.practical[k] === "string" && a.practical[k].length > 4)),
  dynamicOfficialNotice: data.attractions.every((a) => JSON.stringify(a.practical).includes("官方")),
  objectKindAll: data.attractions.every((a) => a.objectKind && a.coordNotes && a.coordAccuracy && a.coordSource)
};
if (contentProblems.length) issue("站点内容校验失败：" + contentProblems.slice(0, 8).join("; "));

// ---------------- B. 照片 ----------------
const selMap = selected.selected;
const photoChecks = [];
const photoProblems = [];
for (const a of data.attractions) {
  const ph = a.photo;
  const sel = selMap[a.id];
  const rec = { id: a.id, name: a.name, file: ph.file, title: ph.title, artist: ph.artist, license: ph.license, licenseStatus: ph.licenseStatus, licenseWarning: ph.licenseWarning, page: ph.page };
  if (!sel) { photoProblems.push(a.id + ":not-in-selected"); photoChecks.push({ ...rec, ok: false }); continue; }
  const buf = fs.readFileSync(P(ph.file));
  const meta = await sharp(buf).metadata();
  const sha = sha256(buf);
  rec.bytes = buf.length;
  rec.format = meta.format;
  rec.width = meta.width;
  rec.height = meta.height;
  rec.sha256 = sha;
  let rawOk = null;
  if (sel.sourceFile && fs.existsSync(P(sel.sourceFile))) rawOk = sha256(fs.readFileSync(P(sel.sourceFile))) === sel.rawSha256;
  rec.rawSourceExists = !!(sel.sourceFile && fs.existsSync(P(sel.sourceFile)));
  rec.rawShaMatches = rawOk;
  const checks = {
    jpeg: meta.format === "jpeg",
    width400: (meta.width || 0) >= 400,
    shaMatchesSelected: sha === sel.finalSha256,
    shaMatchesBuild: sha === ph.finalSha256,
    dimsMatch: meta.width === sel.finalWidth && meta.height === sel.finalHeight && meta.width === ph.w && meta.height === ph.h,
    selectedChecked: sel.checked === true,
    artistMatch: sel.artist === ph.artist,
    licenseMatch: sel.license === ph.license,
    pageMatch: /^https?:\/\//.test(sel.page || "") && sel.page === ph.page,
    licenseStatusMatch: sel.licenseStatus === ph.licenseStatus,
    rawSourceOk: rawOk === true
  };
  rec.checks = checks;
  rec.ok = Object.values(checks).every(Boolean);
  if (!rec.ok) photoProblems.push(a.id + ":" + Object.entries(checks).filter(([, v]) => !v).map(([k]) => k).join(","));
  photoChecks.push(rec);
}
const unauth = data.attractions.filter((a) => a.photo.licenseStatus === "unconfirmed").map((a) => a.id).sort();
audit.checks.photos = {
  count: photoChecks.length,
  allOk: photoProblems.length === 0,
  problems: photoProblems,
  confirmedOpen: data.attractions.filter((a) => a.photo.licenseStatus === "confirmed-open").length,
  unconfirmed: unauth,
  unconfirmedExpected: JSON.stringify(unauth) === JSON.stringify(UNAUTH),
  unconfirmedWarningExact: data.attractions.filter((a) => a.photo.licenseStatus === "unconfirmed").every((a) => a.photo.licenseWarning === WARN),
  licenseSummaryMatches: selected.licenseSummary && selected.licenseSummary.confirmedOpen === 17 && JSON.stringify([...selected.licenseSummary.unconfirmed].sort()) === JSON.stringify(UNAUTH) && selected.licenseSummary.unconfirmedWarning === WARN,
  checkedAll: photoChecks.every((p) => p.checks && p.checks.selectedChecked),
  details: photoChecks
};
if (photoProblems.length) issue("照片校验失败：" + photoProblems.join("; "));
if (JSON.stringify(unauth) !== JSON.stringify(UNAUTH)) issue("授权未确认站点列表不符");

// ---------------- C. 边界 ----------------
const datavFiles = [];
for (const ent of datavManifest.datav || []) {
  const file = P(ent.file);
  const exists = fs.existsSync(file);
  const buf = exists ? fs.readFileSync(file) : null;
  datavFiles.push({ file: ent.file, url: ent.url, exists, bytes: buf ? buf.length : 0, bytesMatch: buf ? buf.length === ent.bytes : false, shaMatch: buf ? sha256(buf) === ent.sha256 : false, ok: exists && buf.length === ent.bytes && sha256(buf) === ent.sha256 });
}
function ringStats(geom) {
  const polys = geom.type === "MultiPolygon" ? geom.coordinates : geom.type === "Polygon" ? [geom.coordinates] : [];
  let rings = 0, minPts = Infinity, holes = 0, degenerate = 0, areaDeg2 = 0, minLng = Infinity, maxLng = -Infinity, minLat = Infinity, maxLat = -Infinity;
  const ringArea = (ring) => {
    let s = 0;
    for (let i = 0; i < ring.length - 1; i++) s += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1];
    return Math.abs(s / 2);
  };
  for (const poly of polys) {
    for (let ri = 0; ri < poly.length; ri++) {
      const ring = poly[ri];
      rings++; if (ri > 0) holes++;
      minPts = Math.min(minPts, ring.length);
      if (ring.length < 4) degenerate++;
      const a = ringArea(ring);
      if (ri === 0) areaDeg2 += a;
      if (a <= 1e-12) degenerate++;
      for (const [lng, lat] of ring) { minLng = Math.min(minLng, lng); maxLng = Math.max(maxLng, lng); minLat = Math.min(minLat, lat); maxLat = Math.max(maxLat, lat); }
    }
  }
  return { type: geom.type, polygons: polys.length, rings, holes, minRingPoints: minPts, degenerateRings: degenerate, areaDeg2: +areaDeg2.toFixed(6), areaKm2: +(areaDeg2 * 111.32 * Math.cos(33.3 * Math.PI / 180) * 110.57).toFixed(1), bbox: [minLng, minLat, maxLng, maxLat] };
}
const provStats = ringStats(bWgs.province.geometry);
const cityStats = bWgs.cities.map((c) => ({ name: c.name, ...ringStats(c.geometry) }));
const boundaryProblems = [];
if (bWgs.cities.length !== 13) boundaryProblems.push("cities!=13");
if (provStats.type !== "MultiPolygon" || provStats.rings < 3) boundaryProblems.push("province geometry");
if (provStats.areaKm2 < 85000 || provStats.areaKm2 > 130000) boundaryProblems.push("province area implausible");
if (provStats.minRingPoints < 4 || cityStats.some((c) => c.minRingPoints < 4)) boundaryProblems.push("ring<4pts");
if (provStats.degenerateRings || cityStats.some((c) => c.degenerateRings)) boundaryProblems.push("degenerate ring");
if (!bReport.checks.all_valid_topology || !bReport.checks.all_cities_ok || !bReport.checks.province_ok || !bReport.checks.union_ok) boundaryProblems.push("report ok flags");
if (Math.abs(bReport.checks.province_vs_union_area_ratio - 1) > 1e-3) boundaryProblems.push("union ratio");
if (!datavFiles.every((f) => f.ok)) boundaryProblems.push("datav raw files");
audit.checks.boundary = {
  source: bWgs.source, coordinateSystem: bWgs.coordinateSystem, conversion: bWgs.conversion,
  province: provStats, cityCount: cityStats.length, cityAreaSumKm2: +cityStats.reduce((s, c) => s + c.areaKm2, 0).toFixed(1),
  multiPolygonCities: cityStats.filter((c) => c.type === "MultiPolygon").map((c) => c.name),
  holesTotal: provStats.holes + cityStats.reduce((s, c) => s + c.holes, 0),
  reportChecks: bReport.checks,
  datavRawFiles: datavFiles.map((f) => ({ file: f.file, bytes: f.bytes, ok: f.ok })),
  ok: boundaryProblems.length === 0, problems: boundaryProblems
};
if (boundaryProblems.length) issue("边界校验失败：" + boundaryProblems.join("; "));

// ---------------- D. DEM ----------------
const demProblems = [];
let demMin = Infinity, demMax = -Infinity, demOkCount = 0, demBytes = 0;
const tileMap = new Map();
for (const t of demMeta.tiles) {
  const file = P(t.file);
  if (!fs.existsSync(file)) { demProblems.push(t.file + ":missing"); continue; }
  const buf = fs.readFileSync(file);
  if (t.sha256 && sha256(buf) !== t.sha256) demProblems.push(t.file + ":sha");
  const raw = await sharp(buf).ensureAlpha().removeAlpha().raw().toBuffer({ resolveWithObject: true });
  if (raw.info.width !== 256 || raw.info.height !== 256) { demProblems.push(t.file + ":size"); continue; }
  const ch = raw.info.channels;
  let tmin = Infinity, tmax = -Infinity;
  for (let i = 0; i < raw.data.length; i += ch) {
    const elev = raw.data[i] * 256 + raw.data[i + 1] + raw.data[i + 2] / 256 - 32768;
    if (elev < tmin) tmin = elev; if (elev > tmax) tmax = elev;
  }
  if (tmin < demMin) demMin = tmin; if (tmax > demMax) demMax = tmax;
  tileMap.set(t.x + "_" + t.y, raw);
  demOkCount++; demBytes += buf.length;
}
const Z = demMeta.zoom, N = 2 ** Z;
function sampleDem(lng, lat) {
  const wpx = (lng + 180) / 360 * N * 256, wpy = (1 - Math.log(Math.tan(lat * Math.PI / 180) + 1 / Math.cos(lat * Math.PI / 180)) / Math.PI) / 2 * N * 256;
  const px = Math.floor(wpx), py = Math.floor(wpy);
  const tx = Math.floor(px / 256), ty = Math.floor(py / 256);
  const t = tileMap.get(tx + "_" + ty);
  if (!t) return null;
  const x = px - tx * 256, y = py - ty * 256;
  const o = (y * 256 + x) * t.info.channels;
  return +(t.data[o] * 256 + t.data[o + 1] + t.data[o + 2] / 256 - 32768).toFixed(1);
}
const demSamples = {};
for (const a of data.attractions) demSamples[a.id] = sampleDem(a.lng, a.lat);
const meshBuf = Buffer.from(data.grid.heights, "base64");
const heights = new Int16Array(meshBuf.buffer, meshBuf.byteOffset, meshBuf.length / 2);
let hMin = Infinity, hMax = -Infinity;
for (const v of heights) { if (v < hMin) hMin = v; if (v > hMax) hMax = v; }
if (demMeta.tiles.length !== 81 || demOkCount !== 81 || demMeta.okCount !== 81) demProblems.push("tile count/ok");
if (Math.abs(demMin - demMeta.elevationMinM) > 1 || Math.abs(demMax - demMeta.elevationMaxM) > 1) demProblems.push("elev range mismatch decoded=" + demMin.toFixed(1) + ".." + demMax.toFixed(1));
if (heights.length !== data.grid.nx * data.grid.ny) demProblems.push("grid size");
if (Math.abs(hMax - data.grid.hmax) > 1) demProblems.push("grid hmax");
if (!(demSamples.huaguoshan > 100)) demProblems.push("huaguoshan elevation low:" + demSamples.huaguoshan);
if (!(demSamples.zhuozhengyuan < 100)) demProblems.push("zhuozhengyuan elevation high:" + demSamples.zhuozhengyuan);
audit.checks.dem = {
  source: demMeta.source, urlTemplate: demMeta.urlTemplate, zoom: Z, xRange: demMeta.xRange, yRange: demMeta.yRange,
  tiles: demMeta.tiles.length, decodedOk: demOkCount, totalBytes: demBytes,
  decodedElevationMinM: +demMin.toFixed(1), decodedElevationMaxM: +demMax.toFixed(1),
  manifestRange: [demMeta.elevationMinM, demMeta.elevationMaxM],
  grid: { nx: data.grid.nx, ny: data.grid.ny, step: data.grid.step, hmax: data.grid.hmax, decodedMin: hMin, decodedMax: hMax, relief: data.relief },
  stationElevationSamplesM: demSamples,
  ok: demProblems.length === 0, problems: demProblems
};
if (demProblems.length) issue("DEM 校验失败：" + demProblems.join("; "));

// ---------------- E. OSM ----------------
const osmProblems = [];
let osmOk = 0, osmBytes = 0;
for (const t of osmMeta.tiles) {
  const file = P(t.file);
  if (!fs.existsSync(file)) { osmProblems.push(t.file + ":missing"); continue; }
  const buf = fs.readFileSync(file);
  if (t.sha256 && sha256(buf) !== t.sha256) osmProblems.push(t.file + ":sha");
  if (buf.length !== t.bytes) osmProblems.push(t.file + ":bytes");
  osmOk++; osmBytes += buf.length;
}
const osmLayerTotals = {};
for (const [k, v] of Object.entries(osmDecode.layers)) osmLayerTotals[k] = v.decoded;
const clipped = osmClip.clippedFeatureCounts || {};
const clipLayers = osmClip.layers || {};
const osmCounts = {
  place: clipLayers.place?.uniqueNamed ?? null,
  waterPolygons: clipLayers.water?.clippedPolygons ?? null,
  waterway: clipLayers.waterway?.clippedFeatures ?? null,
  waterNames: clipLayers.water_name?.uniqueLabels ?? null,
  mountainPeaks: clipLayers.mountain_peak?.namedUnique ?? null,
  parks: clipLayers.park?.uniqueNamed ?? clipLayers.park?.insideOrBuffer ?? null
};
if (osmMeta.tiles.length !== 306 || osmOk !== 306 || osmMeta.tileCount !== 306 || osmMeta.okCount !== 306 || osmMeta.failedCount !== 0) osmProblems.push("tile count/ok");
if (!/\/\d{8}_\d+_pt\/\{z\}\/\{x\}\/\{y\}\.pbf$/.test(osmMeta.template) || !osmTj.tiles.includes(osmMeta.template)) osmProblems.push("versioned template");
if (osmDecode.tiles.decodedTiles !== 306 || osmDecode.tiles.errors !== 0) osmProblems.push("decode tiles");
if (osmClip.layers.place.decoded !== osmLayerTotals.place || osmClip.layers.water.decoded !== osmLayerTotals.water) osmProblems.push("clip vs decode totals");
for (const k of ["place", "water", "waterway", "water_name", "mountain_peak", "park"]) if (!osmLayerTotals[k]) osmProblems.push("layer missing:" + k);
// 打包图层与裁剪统计的一致性 + 数据范围（省内）
const bbox = data.bbox;
const inBBox = (lng, lat) => lng >= bbox.lng0 - 0.05 && lng <= bbox.lng1 + 0.05 && lat >= bbox.lat0 - 0.05 && lat <= bbox.lat1 + 0.05;
const outOfBox = [];
for (const l of data.lakes) if (!inBBox(l.lng, l.lat)) outOfBox.push("lake:" + l.name);
for (const p of data.peaks) if (!inBBox(p.lng, p.lat)) outOfBox.push("peak:" + p.name);
for (const p of data.parks) if (!inBBox(p.lng, p.lat)) outOfBox.push("park:" + p.name);
for (const c of data.cities) if (!inBBox(c.lng, c.lat)) outOfBox.push("city:" + c.name);
for (const r of data.rivers) for (const line of r.lines) for (const [lng, lat] of line) if (!inBBox(lng, lat)) { outOfBox.push("river:" + r.name); break; }
if (outOfBox.length) osmProblems.push("out-of-bbox:" + [...new Set(outOfBox)].slice(0, 5).join(","));
if (data.prefectures.length !== 13 || data.rivers.length < 100 || data.lakes.length < 10 || data.peaks.length < 10 || data.parks.length < 5 || data.cities.length < 30 || data.riverLabels.length < 10) osmProblems.push("packed layer counts too small");
if (data.lakes.length > (osmCounts.lakesKept ?? 1e9) || data.peaks.length > (osmCounts.namedUnique ?? osmClip.layers.mountain_peak.namedUnique) ) osmProblems.push("packed exceeds clipped");
audit.checks.osm = {
  source: osmClip.source, tilejsonUrl: osmMeta.tilejsonUrl, template: osmMeta.template, release: osmMeta.release, zoom: osmMeta.zoom,
  tileCount: osmMeta.tiles.length, tilesOk: osmOk, tilesEmpty: osmMeta.emptyCount, tilesFailed: osmMeta.failedCount, totalBytes: osmBytes,
  decode: { tiles: osmDecode.tiles.decodedTiles, errors: osmDecode.tiles.errors, layers: osmLayerTotals },
  clipped: { place: osmCounts.place, waterPolygons: osmCounts.waterPolygons, lakesKept: clipLayers.water?.lakesKept, riverPolygonsKept: clipLayers.water?.riverPolygonsKept, waterway: osmCounts.waterway, waterNames: osmCounts.waterNames, mountainPeaks: osmCounts.mountainPeaks, parks: osmCounts.parks, boundaryBufferDeg: osmClip.boundaryBufferDeg },
  packed: { provinceRings: data.province.length, prefectures: data.prefectures.length, rivers: data.rivers.length, riverLabels: data.riverLabels.length, lakes: data.lakes.length, peaks: data.peaks.length, parks: data.parks.length, cities: data.cities.length },
  ok: osmProblems.length === 0, problems: osmProblems
};
if (osmProblems.length) issue("OSM 校验失败：" + osmProblems.join("; "));

// ---------------- F. HTML 内联 ----------------
const htmlPath = P("dist/jiangsu-3d-travel-map.html");
const htmlBuf = fs.readFileSync(htmlPath);
const html = htmlBuf.toString("utf8");
const htmlSha = sha256(htmlBuf);
const htmlProblems = [];
const marker = "window.__JIANGSU_DATA__ = ";
const start = html.indexOf(marker);
let embedded = null;
if (start < 0) htmlProblems.push("embedded data marker missing");
else {
  const end = html.indexOf("</script>", start);
  try { embedded = JSON.parse(html.slice(start + marker.length, end).trim().replace(/;$/, "")); } catch (e) { htmlProblems.push("embedded JSON parse: " + e.message); }
}
const inlinePhotos = [];
if (embedded) {
  if (embedded.attractions.length !== 20) htmlProblems.push("embedded stations!=20");
  if (JSON.stringify(embedded.order) !== JSON.stringify(order)) htmlProblems.push("embedded order");
  if (!embedded.assets || !embedded.assets.terrain?.startsWith("data:image/jpeg;base64,") || !embedded.assets.normal?.startsWith("data:image/jpeg;base64,") || !embedded.assets.mask?.startsWith("data:image/png;base64,")) htmlProblems.push("assets not inline");
  for (const a of embedded.attractions) {
    const m = /^data:image\/jpeg;base64,(.+)$/.exec(a.photo.src || "");
    if (!m) { htmlProblems.push(a.id + ":photo-not-inline-jpeg"); continue; }
    const buf = Buffer.from(m[1], "base64");
    const meta = await sharp(buf).metadata();
    const sel = selMap[a.id];
    const ok = meta.format === "jpeg" && meta.width >= 400 && sha256(buf) === a.photo.finalSha256 && sel && sha256(buf) === sel.finalSha256;
    inlinePhotos.push({ id: a.id, bytes: buf.length, format: meta.format, width: meta.width, height: meta.height, shaMatch: sel ? sha256(buf) === sel.finalSha256 : false, ok });
    if (!ok) htmlProblems.push(a.id + ":inline-photo-check");
  }
  if (embedded.attractions.filter((a) => a.photo.licenseStatus === "unconfirmed").map((a) => a.id).sort().join(",") !== UNAUTH.join(",")) htmlProblems.push("embedded unconfirmed list");
}
const count = (re) => (html.match(re) || []).length;
const htmlFlags = {
  externalScript: /<script[^>]+src=/i.test(html),
  externalCss: /<link[^>]+stylesheet/i.test(html) || /@import\s+url\(/i.test(html),
  cssHttp: /url\(\s*["']?https?:/i.test(html),
  imgHttp: /<img[^>]+src=["']https?:/i.test(html),
  hasWarning: html.includes(WARN),
  warningCount: count(new RegExp(WARN.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "g")),
  hasOfficialNotice: html.includes("以官方当日公告为准"),
  hasRepPointUi: html.includes("代表点说明") && html.includes("代表点类型") && html.includes("定位精度"),
  hasPhotoSourceUi: html.includes("图片来源") && html.includes("授权警示"),
  hasOsmCredit: html.includes("OpenStreetMap") && html.includes("Mapzen") && html.includes("DataV"),
  jiangxiReference: /江西|jiangxi|__jiangxiMap|__JIANGXI_DATA__/.test(html),
  stationNamesPresent: data.attractions.every((a) => html.includes(a.name)),
  unconfirmedNamesPresent: data.attractions.filter((a) => a.photo.licenseStatus === "unconfirmed").every((a) => html.includes(a.name)),
  dataUriJpegCount: count(/data:image\/jpeg;base64,/g),
  dataUriPngCount: count(/data:image\/png;base64,/g),
  inlinePhotoObjects: inlinePhotos.length
};
for (const k of ["externalScript", "externalCss", "cssHttp", "imgHttp", "jiangxiReference"]) if (htmlFlags[k]) htmlProblems.push("html:" + k);
for (const k of ["hasWarning", "hasOfficialNotice", "hasRepPointUi", "hasPhotoSourceUi", "hasOsmCredit", "stationNamesPresent", "unconfirmedNamesPresent"]) if (!htmlFlags[k]) htmlProblems.push("html:missing-" + k);
audit.checks.html = {
  path: path.relative(ROOT, htmlPath), bytes: htmlBuf.length, sha256: htmlSha,
  inlinePhotosOk: inlinePhotos.filter((p) => p.ok).length, inlinePhotosTotal: inlinePhotos.length,
  flags: htmlFlags, inlinePhotos,
  ok: htmlProblems.length === 0, problems: htmlProblems
};
if (htmlProblems.length) issue("HTML 内联校验失败：" + htmlProblems.join("; "));

audit.pass = audit.issues.length === 0;
await fsp.mkdir(P("verify"), { recursive: true });
await fsp.writeFile(P("verify/data-audit.json"), JSON.stringify(audit, null, 2));
console.log(JSON.stringify({ pass: audit.pass, issues: audit.issues, html: { bytes: audit.checks.html.bytes, sha256: audit.checks.html.sha256, inlinePhotosOk: audit.checks.html.inlinePhotosOk }, stations: audit.checks.stations, photos: { allOk: audit.checks.photos.allOk, confirmedOpen: audit.checks.photos.confirmedOpen, unconfirmed: audit.checks.photos.unconfirmed, unconfirmedWarningExact: audit.checks.photos.unconfirmedWarningExact, licenseSummaryMatches: audit.checks.photos.licenseSummaryMatches }, boundary: { ok: audit.checks.boundary.ok, areaKm2: audit.checks.boundary.province.areaKm2, cities: audit.checks.boundary.cityCount, areaSumKm2: audit.checks.boundary.cityAreaSumKm2 }, dem: { ok: audit.checks.dem.ok, tiles: audit.checks.dem.tiles, min: audit.checks.dem.decodedElevationMinM, max: audit.checks.dem.decodedElevationMaxM, grid: audit.checks.dem.grid, samples: { huaguoshan: audit.checks.dem.stationElevationSamplesM.huaguoshan, zhuozhengyuan: audit.checks.dem.stationElevationSamplesM.zhuozhengyuan, redcrown: audit.checks.dem.stationElevationSamplesM.redcrown } }, osm: { ok: audit.checks.osm.ok, tiles: audit.checks.osm.tilesOk, decode: audit.checks.osm.decode, clipped: audit.checks.osm.clipped, packed: audit.checks.osm.packed }, htmlFlags: audit.checks.html.flags }, null, 1));
process.exitCode = audit.pass ? 0 : 1;
