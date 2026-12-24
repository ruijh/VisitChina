import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import sharp from 'sharp';
const R = 'E:/3D地图/henan-guide/';
const J = f => JSON.parse(fs.readFileSync(R + f, 'utf8'));
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const exists = f => fs.existsSync(R + f);
const bytes = f => fs.readFileSync(R + f);
const report = J('verify/report.json');
const summary = J('verify/verification-summary.json');
const buildInfo = J('dist/build-info.json');
const manifest = J('photos/manifest.json');
const stationsDoc = J('data/stations.json');
const htmlBuf = bytes('dist/henan-3d-travel-map.html');
const html = htmlBuf.toString('utf8');
const htmlSha = sha(htmlBuf);
const out = { generatedAt: new Date().toISOString(), html: { path: 'dist/henan-3d-travel-map.html', bytes: htmlBuf.length, sha256: htmlSha } };
out.reportBinding = {
  reportPass: report.overall && report.overall.pass === true,
  summaryPass: summary.pass === true,
  shaStart: report.htmlSha256Start, shaEnd: report.htmlSha256End, shaMatched: report.shaMatched === true,
  shaMatchesDiskHtml: report.htmlSha256Start === htmlSha && report.htmlSha256End === htmlSha && buildInfo.htmlSha256 === htmlSha,
  bytesMatch: report.htmlBytes === htmlBuf.length && buildInfo.htmlBytes === htmlBuf.length,
  failedChecks: report.overall && report.overall.failedChecks,
  failedHistoryFiles: fs.existsSync(R + 'verify/failed-history') ? fs.readdirSync(R + 'verify/failed-history').filter(x => /failed/.test(x)) : []
};
const htmlTests = {};
const dataStartMark = 'window.__HENAN_DATA__=';
const ds = html.indexOf(dataStartMark);
const de = html.indexOf(';</script>', ds);
const embedded = JSON.parse(html.slice(ds + dataStartMark.length, de));
const resourceAttrExternal = html.match(/<(?:script|link|img|iframe|source|video|audio)[^>]+(?:src|href)\s*=\s*["'](?:https?:)?\/\//gi) || [];
htmlTests.inline = {
  scriptTags: (html.match(/<script\b/gi) || []).length,
  scriptTagsWithSrc: (html.match(/<script\b[^>]*\bsrc\s*=/gi) || []).length,
  linkTags: (html.match(/<link\b/gi) || []).length,
  iframeTags: (html.match(/<iframe\b/gi) || []).length,
  externalResourceAttrs: resourceAttrExternal.length,
  embeddedPhotoDataUris: (html.match(/data:image\/jpeg;base64,/g) || []).length,
  embeddedDataParsed: true, embeddedStationCount: embedded.stations.length
};
const htmlDecoded = html.replace(/\\u([0-9a-fA-F]{4})/g, (_, h) => String.fromCharCode(parseInt(h, 16)));
htmlTests.requiredTexts = {
  note: '页面脚本经 esbuild 压缩后中文以 \\uXXXX 转义，文本存在性同时在原始 HTML 与解码后的 HTML 上检查',
  unconfirmedWarnExactInHtml: htmlDecoded.includes('授权未确认：公开再利用前须先获得权利人许可'),
  unconfirmedWarnCountDecoded: (htmlDecoded.match(/授权未确认：公开再利用前须先获得权利人许可/g) || []).length,
  dynamicDisclaimerInHtml: htmlDecoded.includes('动态信息免责声明') && htmlDecoded.includes('以官方当日公告为准'),
  officialNoticeInHtml: htmlDecoded.includes('出行前请以景区/官方当日公告为准')
};
htmlTests.embedded = {
  stations: embedded.stations.length,
  allPhotoDataUri: embedded.stations.every(s => /^data:image\/jpeg;base64,/.test(s.photo.dataUri || '')),
  allWidthAtLeast400: embedded.stations.every(s => s.photo.width >= 400 && s.photo.height > 0),
  allChecked: embedded.stations.every(s => s.photo.checked === true),
  minHighlights: Math.min(...embedded.stations.map(s => s.highlights.length)),
  minTips: Math.min(...embedded.stations.map(s => s.tips.length)),
  allPractical6: embedded.stations.every(s => ['ticket','booking','hours','transport','bestSeason','duration'].every(k => s.practical[k] && /参考|官方/.test(s.practical[k]))),
  allHaveCoordSourceAndKind: embedded.stations.every(s => s.coordSource && s.objectKind),
  unconfirmed: embedded.stations.filter(s => s.photo.licenseStatus !== 'open-confirmed').map(s => ({ id: s.id, name: s.name, warn: s.photo.licenseWarning, hasExactWarn: s.photo.licenseWarning === '授权未确认：公开再利用前须先获得权利人许可' })),
  stationOrder: embedded.stations.map(s => ({ order: s.order, id: s.id, name: s.name, city: s.city })),
  cityCount: new Set(embedded.stations.map(s => s.city)).size,
  cities: [...new Set(embedded.stations.map(s => s.city))]
};
htmlTests.pass = htmlTests.inline.scriptTagsWithSrc === 0 && htmlTests.inline.linkTags === 0 && htmlTests.inline.externalResourceAttrs === 0 && htmlTests.inline.embeddedPhotoDataUris === 20 && htmlTests.requiredTexts.unconfirmedWarnExactInHtml && htmlTests.requiredTexts.dynamicDisclaimerInHtml && htmlTests.embedded.stations === 20 && htmlTests.embedded.allPhotoDataUri && htmlTests.embedded.allWidthAtLeast400 && htmlTests.embedded.allChecked && htmlTests.embedded.minHighlights >= 5 && htmlTests.embedded.minTips >= 3 && htmlTests.embedded.allPractical6 && htmlTests.embedded.unconfirmed.length === 5 && htmlTests.embedded.unconfirmed.every(x => x.hasExactWarn);
out.htmlChecks = htmlTests;
// ---- photo audit ----
const photos = [];
for (const [id, m] of Object.entries(manifest.stations)) {
  const c = m.chosen, p = 'photos/' + id + '/web.jpg';
  const buf = bytes(p), meta = await sharp(buf).metadata();
  const sf = c.sourceFile || {};
  const srcExists = sf.path && exists(sf.path);
  const srcBuf = srcExists ? bytes(sf.path) : null;
  const isOpen = typeof c.licenseStatus === 'string' && c.licenseStatus.startsWith('commons-listed-open-license') && !!c.licenseShort;
  const emb = embedded.stations.find(s => s.id === id);
  const embSha = emb && /^data:image\/jpeg;base64,/.test(emb.photo.dataUri) ? sha(Buffer.from(emb.photo.dataUri.split(',')[1], 'base64')) : null;
  photos.push({
    id, name: m.name, file: p, bytes: buf.length, sha256: sha(buf), decodeFormat: meta.format, width: meta.width, height: meta.height,
    decodeOk: meta.format === 'jpeg' && meta.width >= 400 && meta.height > 0,
    shaMatchesManifest: sha(buf) === (c.webFile && c.webFile.sha256), bytesMatchManifest: buf.length === (c.webFile && c.webFile.bytes),
    embeddedShaMatches: embSha === sha(buf),
    sourceExists: !!srcExists, sourceShaMatches: !!(srcBuf && sha(srcBuf) === sf.sha256),
    artist: c.artist || '', sourcePage: c.descriptionUrl || '', license: c.licenseShort || '', licenseStatus: c.licenseStatus, licenseWarning: c.licenseWarning || null,
    checked: c.checked === true, visualChecked: !!(c.visualCheck && c.visualCheck.checked === true), visualTool: c.visualCheck && c.visualCheck.tool,
    visualVerdict: c.visualCheck && c.visualCheck.verdict, visualNotes: c.visualCheck && c.visualCheck.notes,
    metadataChecks: c.metadataCheck && c.metadataCheck.checks
  });
}
out.photoAudit = {
  count: photos.length,
  allDecodeOk: photos.every(x => x.decodeOk && x.width >= 400),
  allShaMatch: photos.every(x => x.shaMatchesManifest && x.bytesMatchManifest && x.embeddedShaMatches && x.sourceExists && x.sourceShaMatches),
  allChecked: photos.every(x => x.checked && x.visualChecked && x.visualVerdict === '相符'),
  visualToolUsed: 'mcode-tools upload_temp_url + connector__matrix__describe_images',
  openLicenseCount: photos.filter(x => x.licenseStatus.startsWith('commons-listed-open-license')).length,
  unconfirmedCount: photos.filter(x => !x.licenseStatus.startsWith('commons-listed-open-license')).length,
  unconfirmed: photos.filter(x => !x.licenseStatus.startsWith('commons-listed-open-license')).map(x => ({ id: x.id, name: x.name, license: x.license, licenseStatus: x.licenseStatus, licenseWarning: x.licenseWarning, checked: x.checked, visualChecked: x.visualChecked })),
  visualResultsFile: 'verify/vision-merged.json', items: photos
};
out.photoAudit.pass = out.photoAudit.count === 20 && out.photoAudit.allDecodeOk && out.photoAudit.allShaMatch && out.photoAudit.allChecked && out.photoAudit.unconfirmed.every(x => x.licenseWarning === '授权未确认：公开再利用前须先获得权利人许可');
// ---- boundary audit ----
const b = J('data/geo/boundary-report.json'), gw = J('data/web/geo-web.json');
function ringArea(r) { let a = 0; for (let i = 0; i < r.length - 1; i++) a += r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1]; return a / 2; }
const allRings = [];
for (const poly of gw.province.polygons) for (const ring of poly) allRings.push(ring);
const dl = b.downloads || [];
const dlChecks = dl.map(d => { const p = 'data/geo/datav/raw/' + d.name; if (!exists(p)) return { name: d.name, exists: false, recordedStatus: d.status || null, recordedError: d.error || null }; const buf = bytes(p); return { name: d.name, exists: true, bytes: buf.length, bytesMatch: buf.length === d.bytes, shaMatch: sha(buf) === d.sha256 }; });
const existingDl = dlChecks.filter(x => x.exists), missingDl = dlChecks.filter(x => !x.exists);
const raw410000 = dlChecks.find(x => x.name === '410000.json');
out.boundaryAudit = {
  source: b.source, rawGcj02Preserved: !!(raw410000 && raw410000.exists && raw410000.shaMatch && raw410000.bytesMatch && existingDl.every(x => x.shaMatch && x.bytesMatch)), downloadsChecked: dlChecks.length, existingDownloads: existingDl.length, missingDownloads: missingDl,
  rawFiles: dlChecks, crsConversion: b.crsConversion,
  province: b.checks.province, cityCount: b.checks.cities.count, allCitiesValid: b.checks.cities.allValid,
  webGeometry: { polygons: gw.province.polygons.length, rings: allRings.length, minRingPoints: Math.min(...allRings.map(r => r.length)), closedRings: allRings.filter(r => r[0][0] === r[r.length - 1][0] && r[0][1] === r[r.length - 1][1]).length, zeroAreaRings: allRings.filter(r => Math.abs(ringArea(r)) === 0).length, signedAreaDeg2AbsSum: Math.abs(allRings.reduce((s, r) => s + ringArea(r), 0)) },
  crs: gw.crs, webCities: gw.cities.length
};
out.boundaryAudit.pass = out.boundaryAudit.rawGcj02Preserved && raw410000 && raw410000.exists && out.boundaryAudit.missingDownloads.every(x => x.recordedStatus === 'missing') && b.checks.province.pass && b.checks.province.valid && b.checks.cities.allValid && out.boundaryAudit.cityCount === 18 && out.boundaryAudit.webGeometry.minRingPoints >= 4 && out.boundaryAudit.webGeometry.zeroAreaRings === 0 && out.boundaryAudit.webGeometry.closedRings === allRings.length;
// ---- DEM audit ----
const dem = J('data/geo/dem/dem-report.json'), dm = J('data/geo/dem/tiles-manifest.json'), dgrid = J('data/geo/dem/henan-dem-grid.json');
const demBin = bytes('data/geo/dem/henan-dem-grid.bin');
let mn = 32767, mx = -32768; for (let i = 0; i < demBin.length; i += 2) { const v = demBin.readInt16LE(i); if (v < mn) mn = v; if (v > mx) mx = v; }
const demTilesDir = 'data/geo/dem/tiles/10'; let demPng = 0, demMeta = 0, demTileDirs = 0;
for (const xd of fs.readdirSync(R + demTilesDir, { withFileTypes: true })) { if (!xd.isDirectory()) continue; demTileDirs++; for (const f of fs.readdirSync(R + demTilesDir + '/' + xd.name)) { if (f.endsWith('.png')) demPng++; if (f.endsWith('.png.meta.json')) demMeta++; } }
const sampleTile = R + demTilesDir + '/' + dm.results[0].x + '/' + dm.results[0].y + '.png';
const stMeta = exists(sampleTile.replace(R, '')) ? await sharp(bytes(sampleTile.replace(R, ''))).metadata() : null;
out.demAudit = {
  source: dem.source, template: dem.template, zoom: dem.zoom, tileRange: dem.tileRange, tilesExpected: dem.tileCountExpected, tilesOk: dem.tilesOk, tilesFailed: dem.tilesFailed,
  manifestCount: dm.count, manifestOk: dm.ok, manifestAllStatusOk: dm.results.every(r => r.status === 'ok' && r.z === 10), diskPngTiles: demPng, diskMetaFiles: demMeta, tileXDirectories: demTileDirs,
  decodedFormula: dem.decodedFormula, mosaic: dem.mosaic, elevationStatsWithinHenanMetres: dem.elevationStatsWithinHenanMetres,
  grid: { w: dgrid.gridWidth, h: dgrid.gridHeight, z: dgrid.z, binBytes: demBin.length, expectedBytes: dgrid.gridWidth * dgrid.gridHeight * 2, binSha256: sha(demBin), minRawInt16: mn, maxRawInt16: mx },
  sampleTileDecode: stMeta ? { format: stMeta.format, width: stMeta.width, height: stMeta.height } : null,
  sourceOutlierCleaning: dem.sourceOutlierCleaning
};
out.demAudit.pass = dem.tilesOk === 342 && dem.tilesFailed === 0 && dm.count === 342 && demPng === 342 && demMeta === 342 && dem.decodedFormula === 'R*256 + G + B/256 - 32768' && demBin.length === dgrid.gridWidth * dgrid.gridHeight * 2 && stMeta && stMeta.width === 256 && stMeta.height === 256 && mx > 1000 && mn >= 0;
// ---- OSM audit ----
const osm = J('data/geo/osm/osm-report.json'), om = J('data/geo/osm/tiles-manifest.json'), od = J('data/geo/osm/henan-osm.json');
const osmTilesDir = 'data/geo/osm/tiles/10'; let osmPbf = 0, osmMeta = 0, osmTileDirs = 0;
for (const xd of fs.readdirSync(R + osmTilesDir, { withFileTypes: true })) { if (!xd.isDirectory()) continue; osmTileDirs++; for (const f of fs.readdirSync(R + osmTilesDir + '/' + xd.name)) { if (f.endsWith('.pbf')) osmPbf++; if (f.endsWith('.pbf.meta.json')) osmMeta++; } }
function checkCoords(o, box, tol, st) { if (Array.isArray(o)) { if (o.length === 2 && typeof o[0] === 'number' && typeof o[1] === 'number') { st.n++; const [x, y] = o; if (x < box[0] - tol || x > box[2] + tol || y < box[1] - tol || y > box[3] + tol) st.out++; } else for (const v of o) checkCoords(v, box, tol, st); } else if (o && typeof o === 'object') { for (const v of Object.values(o)) checkCoords(v, box, tol, st); } return st; }
const pbox = osm.checks.provinceBounds, tol = 0.02;
const layerChecks = {};
for (const layer of ['place','water','waterway','water_name','mountain_peak','park']) layerChecks[layer] = { rawKept: osm.rawStats[layer] && osm.rawStats[layer].kept, tilesWithLayer: osm.rawStats[layer] && osm.rawStats[layer].tilesWithLayer, tilesWithoutLayer: osm.rawStats[layer] && osm.rawStats[layer].tilesWithoutLayer };
const wStats = checkCoords(od.water, pbox, tol, { n: 0, out: 0 });
const wwStats = checkCoords(od.waterway, pbox, tol, { n: 0, out: 0 });
const pStats = checkCoords(od.park, pbox, tol, { n: 0, out: 0 });
function waterGeomOk(list) { let minPts = Infinity, bad = 0, area = 0; for (const f of list) { const g = f.geometry || f; const polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : []; for (const poly of polys) for (const ring of poly) { if (ring.length < 4) bad++; minPts = Math.min(minPts, ring.length); area += Math.abs(ringArea(ring)); } } return { count: list.length, minRingPoints: minPts, badRings: bad, areaDeg2: +area.toFixed(6) }; }
const wGeom = waterGeomOk(od.water);
out.osmAudit = {
  source: osm.source, template: osm.template, attribution: od.meta.attribution, crs: od.meta.crs,
  tilejson: { url: 'https://tiles.openfreemap.org/planet', version: om.tilejsonMeta && om.tilejsonMeta.version, httpStatus: om.tilejsonMeta && om.tilejsonMeta.httpStatus, sha256: om.tilejsonMeta && om.tilejsonMeta.sha256 },
  tiles: { z: osm.zoom, manifestCount: om.count, ok: om.ok, empty: om.empty, failed: om.failed, diskPbf: osmPbf, diskMeta: osmMeta, tileXDirectories: osmTileDirs, minBytes: Math.min(...om.results.map(r => r.bytes)), maxBytes: Math.max(...om.results.map(r => r.bytes)) },
  layerChecks, rawStats: osm.rawStats, kept: { water: od.water.length, waterway: od.waterway.length, park: od.park.length, place: (od.meta.place || []).length, peak: (od.meta.peak || []).length, waterName: (od.meta.waterName || []).length },
  geometry: { water: wGeom, coordsWithinProvinceTolerance: { toleranceDeg: tol, water: wStats, waterway: wwStats, park: pStats } },
  reportChecks: osm.checks
};
out.osmAudit.pass = om.count === 342 && om.ok === 342 && om.empty === 0 && om.failed === 0 && osmPbf === 342 && osmMeta === 342 && osm.checks.pass === true && osm.checks.targetLayersAllObserved.layers ? false : (om.count === 342 && om.ok === 342 && om.empty === 0 && om.failed === 0 && osmPbf === 342 && osmMeta === 342 && osm.checks.pass === true && osm.checks.allRingsGe4Points === true && wGeom.badRings === 0 && wStats.out === 0 && wwStats.out === 0 && pStats.out === 0 && wwStats.n > 1000 && od.water.length === 825 && od.waterway.length === 788 && od.park.length === 86 && (od.meta.place || []).length === 460 && (od.meta.peak || []).length === 279 && (od.meta.waterName || []).length === 28);
out.checksSummary = {
  reportBinding: out.reportBinding.reportPass && out.reportBinding.summaryPass && out.reportBinding.shaMatchesDiskHtml && out.reportBinding.bytesMatch && out.reportBinding.shaMatched,
  htmlChecks: htmlTests.pass, photoAudit: out.photoAudit.pass, boundaryAudit: out.boundaryAudit.pass, demAudit: out.demAudit.pass, osmAudit: out.osmAudit.pass
};
out.pass = Object.values(out.checksSummary).every(Boolean);
fs.writeFileSync(R + 'verify/data-audit.json', JSON.stringify(out, null, 1), 'utf8');
console.log(JSON.stringify({ pass: out.pass, summary: out.checksSummary, htmlSha }));
