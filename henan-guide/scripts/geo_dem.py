# -*- coding: utf-8 -*-
"""Independent Henan DEM pipeline: Mapzen Terrarium z10 tiles -> elevation mosaic -> province stats -> web grid."""
import os, sys, json, time, math, hashlib, datetime, io, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo')
TILES = os.path.join(GEO, 'dem', 'tiles', '10')
os.makedirs(TILES, exist_ok=True)
UA = {'User-Agent': 'henan-guide-research/1.0 (independent terrain audit)'}
Z = 10
TPL = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
NOW = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()

def lon2x(lon, z=Z): return int(math.floor((lon + 180.0) / 360.0 * (2 ** z)))
def lat2y(lat, z=Z):
    r = math.radians(lat)
    return int(math.floor((1.0 - math.log(math.tan(r) + 1.0 / math.cos(r)) / math.pi) / 2.0 * (2 ** z)))
def x2lon(x, z=Z): return x / (2 ** z) * 360.0 - 180.0
def y2lat(y, z=Z):
    n = math.pi - 2.0 * math.pi * y / (2 ** z)
    return math.degrees(math.atan(math.sinh(n)))

def fetch_tile(x, y, tries=4):
    d = os.path.join(TILES, str(x)); os.makedirs(d, exist_ok=True)
    path = os.path.join(d, str(y) + '.png'); meta_path = path + '.meta.json'
    if os.path.exists(path) and os.path.exists(meta_path):
        try:
            m = json.load(open(meta_path, encoding='utf-8'))
            b = open(path, 'rb').read()
            if hashlib.sha256(b).hexdigest() == m.get('sha256'):
                Image.open(io.BytesIO(b)).verify(); return m
        except Exception:
            pass
    url = TPL.format(z=Z, x=x, y=y); errs = []
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                status = r.status; ct = r.headers.get('content-type', ''); b = r.read()
            if status != 200 or 'png' not in ct.lower() or len(b) < 100: raise ValueError('bad tile status=%s ct=%s len=%s' % (status, ct, len(b)))
            if b[:8] != b'\x89PNG\r\n\x1a\n': raise ValueError('not PNG bytes')
            im = Image.open(io.BytesIO(b))
            if im.size != (256, 256): raise ValueError('unexpected size %s' % (im.size,))
            open(path, 'wb').write(b)
            m = {'z': Z, 'x': x, 'y': y, 'url': url, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(), 'contentType': ct, 'downloadedAt': NOW(), 'attempts': attempt, 'status': 'ok'}
            json.dump(m, open(meta_path, 'w', encoding='utf-8'))
            return m
        except Exception as e:
            errs.append('%s: %s' % (type(e).__name__, str(e)[:120])); time.sleep(0.8 * attempt)
    m = {'z': Z, 'x': x, 'y': y, 'url': url, 'status': 'failed', 'errors': errs, 'recordedAt': NOW()}
    json.dump(m, open(meta_path, 'w', encoding='utf-8'))
    return m

def decode_tile(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float64)
    return a[:, :, 0] * 256.0 + a[:, :, 1] + a[:, :, 2] / 256.0 - 32768.0

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'all'
    prov = json.load(open(os.path.join(GEO, 'datav', 'wgs84', 'province.json'), encoding='utf-8'))
    geom = prov['features'][0]['geometry']
    outer = geom['coordinates'][0][0]
    allx = [p[0] for p in outer]; ally = [p[1] for p in outer]
    pad = 0.03
    lon0, lon1 = min(allx) - pad, max(allx) + pad; lat0, lat1 = min(ally) - pad, max(ally) + pad
    x0, x1 = lon2x(lon0), lon2x(lon1); y0, y1 = lat2y(lat1), lat2y(lat0)
    tiles = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    manifest_path = os.path.join(GEO, 'dem', 'tiles-manifest.json')
    print('tile range z=%d x=%d..%d y=%d..%d count=%d' % (Z, x0, x1, y0, y1, len(tiles)), flush=True)
    results = []; done = 0
    if mode in ('all', 'download'):
        with ThreadPoolExecutor(max_workers=10) as ex:
            futs = {ex.submit(fetch_tile, x, y): (x, y) for x, y in tiles}
            for fut in as_completed(futs):
                results.append(fut.result()); done += 1
                if done % 20 == 0 or done == len(tiles):
                    print('tiles', done, '/', len(tiles), 'ok', sum(1 for r in results if r.get('status') == 'ok'), flush=True)
                    json.dump({'z': Z, 'template': TPL, 'range': {'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1}, 'count': len(tiles), 'ok': sum(1 for r in results if r.get('status') == 'ok'), 'results': sorted(results, key=lambda r: (r['y'], r['x']))}, open(manifest_path, 'w', encoding='utf-8'), ensure_ascii=False)
        if mode == 'download': return
    else:
        for (x, y) in tiles:
            mp = os.path.join(TILES, str(x), str(y) + '.png.meta.json')
            results.append(json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else {'z': Z, 'x': x, 'y': y, 'status': 'failed'})
    failed = [r for r in results if r.get('status') != 'ok']; ok = [r for r in results if r.get('status') == 'ok']
    w = (x1 - x0 + 1) * 256; h = (y1 - y0 + 1) * 256
    mosaic = np.full((h, w), np.nan, dtype=np.float32)
    for r in ok:
        mosaic[(r['y'] - y0) * 256:(r['y'] - y0 + 1) * 256, (r['x'] - x0) * 256:(r['x'] - x0 + 1) * 256] = decode_tile(os.path.join(TILES, str(r['x']), str(r['y']) + '.png')).astype(np.float32)
    # --- outlier cleaning: isolated negative pixels occur in the source Terrarium z10 tiles (sensor/sink artefacts) ---
    raw_finite = np.isfinite(mosaic)
    anom = raw_finite & (mosaic < 0.0)
    anom_idx = np.argwhere(anom)
    anom_count = int(len(anom_idx)); anom_raw_min = float(np.nanmin(mosaic)); anom_raw_max = float(np.nanmax(mosaic))
    anom_fix_diff = []
    for (iy, ix) in anom_idx:
        y0w = max(0, iy - 2); y1w = min(h, iy + 3); x0w = max(0, ix - 2); x1w = min(w, ix + 3)
        win = mosaic[y0w:y1w, x0w:x1w]
        good = win[np.isfinite(win) & (win >= 0.0)]
        if good.size:
            med = float(np.median(good)); anom_fix_diff.append(med - float(mosaic[iy, ix])); mosaic[iy, ix] = med
    clean_stats_note = {'anomalyRule': 'source pixel elevation < 0 m inside mosaic; replaced by median of valid pixels in 5x5 neighbourhood', 'anomalyPixelsCorrected': anom_count,
                        'rawMosaicMinM': round(anom_raw_min, 2), 'rawMosaicMaxM': round(anom_raw_max, 2), 'medianCorrectionM': round(float(np.median(anom_fix_diff)), 1) if anom_fix_diff else None,
                        'sampleAnomalyLonLat': [[round(x2lon(x0 + (ix + 0.5) / 256.0), 4), round(y2lat(y0 + (iy + 0.5) / 256.0), 4)] for (iy, ix) in anom_idx[:8]]}
    mask_img = Image.new('1', (w, h), 0); dr = ImageDraw.Draw(mask_img)
    def px(lon, lat):
        fx = (lon / 360.0 + 0.5) * (2 ** Z) * 256.0 - x0 * 256.0
        rr = math.radians(lat)
        fy = (1.0 - math.log(math.tan(rr) + 1.0 / math.cos(rr)) / math.pi) / 2.0 * (2 ** Z) * 256.0 - y0 * 256.0
        return (fx, fy)
    for poly in geom['coordinates']:
        dr.polygon([px(p[0], p[1]) for p in poly[0]], fill=1)
        for hole in poly[1:]: dr.polygon([px(p[0], p[1]) for p in hole], fill=0)
    mask = np.asarray(mask_img).astype(bool) & ~np.isnan(mosaic)
    vals = mosaic[mask]
    stats = {'min': float(vals.min()), 'max': float(vals.max()), 'mean': float(vals.mean()), 'p01': float(np.percentile(vals, 1)), 'p50': float(np.percentile(vals, 50)), 'p99': float(np.percentile(vals, 99)), 'pixels': int(vals.size)}
    gm = {'lonMin': x2lon(x0), 'lonMax': x2lon(x1 + 1), 'latMax': y2lat(y0), 'latMin': y2lat(y1 + 1), 'width': w, 'height': h}
    GW, GH = 448, 432
    from shapely.geometry import shape
    from shapely import contains_xy
    prov_geom = shape(geom)
    mos_img = Image.fromarray(np.where(np.isnan(mosaic), 0, mosaic).astype(np.float32), mode='F').resize((GW, GH), Image.BILINEAR)
    grid = np.asarray(mos_img).astype(np.float64)
    lons = gm['lonMin'] + (np.arange(GW) + 0.5) / GW * (gm['lonMax'] - gm['lonMin'])
    lats = gm['latMax'] - (np.arange(GH) + 0.5) / GH * (gm['latMax'] - gm['latMin'])
    LON, LAT = np.meshgrid(lons, lats); gmask = contains_xy(prov_geom, LON, LAT); gin = grid[gmask]
    grid_stats = {'min': float(gin.min()), 'max': float(gin.max()), 'mean': float(gin.mean()), 'insideCells': int(gmask.sum()), 'totalCells': GW * GH}
    grid_i16 = np.clip(np.rint(grid), -32000, 32000).astype('<i2')
    np.save(os.path.join(GEO, 'dem', 'henan-dem-i16.npy'), grid_i16)
    open(os.path.join(GEO, 'dem', 'henan-dem-grid.bin'), 'wb').write(grid_i16.tobytes())
    meta = {'z': Z, 'gridWidth': GW, 'gridHeight': GH, 'bbox': [gm['lonMin'], gm['latMin'], gm['lonMax'], gm['latMax']], 'gridMaskCoverage': float(gmask.mean()), 'elevationUnit': 'metre (int16, rounded)', 'source': TPL, 'decodedWith': 'elev = R*256 + G + B/256 - 32768'}
    json.dump(meta, open(os.path.join(GEO, 'dem', 'henan-dem-grid.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    samples = []
    st_path = os.path.join(ROOT, 'data', 'stations.json')
    if os.path.exists(st_path):
        sj = json.load(open(st_path, encoding='utf-8')); slist = sj.get('stations', sj) if isinstance(sj, dict) else sj
        for s in slist:
            lon, lat = s['lon'], s['lat']
            fx = (lon / 360.0 + 0.5) * (2 ** Z) * 256.0 - x0 * 256.0; rr = math.radians(lat)
            fy = (1.0 - math.log(math.tan(rr) + 1.0 / math.cos(rr)) / math.pi) / 2.0 * (2 ** Z) * 256.0 - y0 * 256.0
            gx, gy = int(fx), int(fy); patch = mosaic[max(0, gy - 2):gy + 3, max(0, gx - 2):gx + 3]
            fin = np.isfinite(patch)
            samples.append({'id': s.get('id'), 'name': s.get('name'), 'lon': lon, 'lat': lat, 'elevMosaicM': round(float(np.nanmedian(patch)), 1) if fin.any() else None, 'envelope3x3MinM': round(float(np.nanmin(patch)), 1) if fin.any() else None, 'envelope3x3MaxM': round(float(np.nanmax(patch)), 1) if fin.any() else None})
    report = {'generatedAt': NOW(), 'source': 'Mapzen Terrarium (AWS elevation-tiles-prod)', 'template': TPL, 'zoom': Z, 'tileRange': {'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1}, 'tileCountExpected': len(tiles), 'tilesOk': len(ok), 'tilesFailed': len(failed),
              'failedTiles': [{'x': f['x'], 'y': f['y'], 'errors': f.get('errors')} for f in failed], 'totalTileBytes': int(sum(r.get('bytes', 0) for r in ok)), 'mosaic': gm, 'decodedFormula': 'R*256 + G + B/256 - 32768',
              'elevationStatsWithinHenanMetres': {k: (round(v, 2) if isinstance(v, float) else v) for k, v in stats.items()}, 'webGrid': {**meta, 'heightStatsWithinHenan': {k: (round(v, 2) if isinstance(v, float) else v) for k, v in grid_stats.items()}},
              'sourceOutlierCleaning': clean_stats_note, 'stationSamples': samples, 'sanity': {'minAboveMinus50': stats['min'] > -50, 'minBelow200': stats['min'] < 200, 'maxAbove1500': stats['max'] > 1500, 'maxBelow3000': stats['max'] < 3000, 'pass': bool(stats['min'] > -50 and stats['min'] < 200 and stats['max'] > 1500 and stats['max'] < 3000)},
              'tiles': [{'z': r['z'], 'x': r['x'], 'y': r['y'], 'bytes': r.get('bytes'), 'sha256': r.get('sha256'), 'url': r.get('url')} for r in sorted(ok, key=lambda r: (r['y'], r['x']))]}
    print('OUTLIERS', json.dumps(clean_stats_note, ensure_ascii=False))
    json.dump(report, open(os.path.join(GEO, 'dem', 'dem-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DEM tiles ok', len(ok), 'failed', len(failed), 'bytes', report['totalTileBytes'])
    print('ELEV within Henan (m):', {k: (round(v, 1) if isinstance(v, float) else v) for k, v in stats.items()})
    print('GRID:', json.dumps(meta), json.dumps(grid_stats))
    print('SANITY', report['sanity'])
    if samples: print('STATION SAMPLES:', json.dumps(samples, ensure_ascii=False))
    if failed: print('FAILED TILES:', [(f['x'], f['y'], f.get('errors')) for f in failed])

if __name__ == '__main__':
    main()
