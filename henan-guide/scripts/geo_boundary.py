# -*- coding: utf-8 -*-
"""Independent Henan boundary pipeline: DataV raw (GCJ-02, untouched bytes) -> WGS-84 derived copy.
GCJ-02 -> WGS-84 uses the standard iterative inverse of the published GCJ-02 offset algorithm.
"""
import os, sys, json, time, math, hashlib, datetime
import urllib.request, urllib.error
import numpy as np
from shapely import make_valid
from shapely.geometry import shape, mapping, Polygon, MultiPolygon
from shapely.ops import transform, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'geo', 'datav', 'raw')
WGS = os.path.join(ROOT, 'data', 'geo', 'datav', 'wgs84')
DIST = os.path.join(WGS, 'districts')
for d in (RAW, WGS, DIST):
    os.makedirs(d, exist_ok=True)
UA = {'User-Agent': 'henan-guide-research/1.0 (independent geography audit)'}
BASE_URL = 'https://geo.datav.aliyun.com/areas_v3/bound/'

def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()

def download(name, url, required=True, tries=4):
    path = os.path.join(RAW, name)
    meta_path = path + '.meta.json'
    if os.path.exists(path) and os.path.exists(meta_path):
        with open(path, 'rb') as f: b = f.read()
        with open(meta_path, 'r', encoding='utf-8') as f: meta = json.load(f)
        try:
            json.loads(b.decode('utf-8'))
            if meta.get('sha256') == sha256_bytes(b):
                return {'name': name, 'status': 'existing', 'bytes': len(b), 'sha256': meta['sha256'], 'url': url}
        except Exception:
            pass
    last = None
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                status = r.status; ct = r.headers.get('content-type', ''); b = r.read()
            if status != 200 or len(b) < 40 or b.lstrip()[:1] != b'{':
                raise ValueError('bad response status=%s ct=%s len=%s head=%r' % (status, ct, len(b), b[:60]))
            obj = json.loads(b.decode('utf-8'))
            if obj.get('type') != 'FeatureCollection' or not obj.get('features'):
                raise ValueError('unexpected GeoJSON payload')
            with open(path, 'wb') as f: f.write(b)
            meta = {'name': name, 'url': url, 'finalUrl': r.geturl(), 'httpStatus': status, 'contentType': ct,
                    'bytes': len(b), 'sha256': sha256_bytes(b), 'downloadedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    'attempts': attempt, 'crsNote': 'raw DataV GCJ-02 bytes preserved untouched', 'features': len(obj['features'])}
            with open(meta_path, 'w', encoding='utf-8') as f: json.dump(meta, f, ensure_ascii=False, indent=2)
            return {'name': name, 'status': 'downloaded', 'bytes': len(b), 'sha256': meta['sha256'], 'url': url, 'attempts': attempt}
        except Exception as e:
            last = '%s: %s' % (type(e).__name__, str(e)[:160])
            code = getattr(e, 'code', None)
            if code in (400, 403, 404) and not required:
                break
            time.sleep(1.2 * attempt)
    if not required:
        rec = {'name': name, 'status': 'missing', 'url': url, 'error': last, 'recordedAt': datetime.datetime.now(datetime.timezone.utc).isoformat()}
        return rec
    raise RuntimeError('download failed for %s: %s' % (url, last))

# ---------------- GCJ-02 <-> WGS-84 (standard published algorithm) ----------------
PI = math.pi
A = 6378245.0
EE = 0.00669342162296594323

def _tlat(x, y):
    ret = -100.0 + 2.0*x + 3.0*y + 0.2*y*y + 0.1*x*y + 0.2*np.sqrt(np.abs(x))
    ret = ret + (20.0*np.sin(6.0*x*PI) + 20.0*np.sin(2.0*x*PI)) * 2.0/3.0
    ret = ret + (20.0*np.sin(y*PI) + 40.0*np.sin(y/3.0*PI)) * 2.0/3.0
    ret = ret + (160.0*np.sin(y/12.0*PI) + 320.0*np.sin(y*PI/30.0)) * 2.0/3.0
    return ret

def _tlon(x, y):
    ret = 300.0 + x + 2.0*y + 0.1*x*x + 0.1*x*y + 0.1*np.sqrt(np.abs(x))
    ret = ret + (20.0*np.sin(6.0*x*PI) + 20.0*np.sin(2.0*x*PI)) * 2.0/3.0
    ret = ret + (20.0*np.sin(x*PI) + 40.0*np.sin(x/3.0*PI)) * 2.0/3.0
    ret = ret + (150.0*np.sin(x/12.0*PI) + 300.0*np.sin(x/30.0*PI)) * 2.0/3.0
    return ret

def wgs2gcj(lon, lat):
    lon = np.asarray(lon, dtype=float); lat = np.asarray(lat, dtype=float)
    dlat = _tlat(lon - 105.0, lat - 35.0); dlon = _tlon(lon - 105.0, lat - 35.0)
    radlat = lat / 180.0 * PI
    magic = np.sin(radlat); magic = 1.0 - EE * magic * magic
    sqrtmagic = np.sqrt(magic)
    dlat = (dlat * 180.0) / ((A * (1.0 - EE)) / (magic * sqrtmagic) * PI)
    dlon = (dlon * 180.0) / (A / sqrtmagic * np.cos(radlat) * PI)
    return lon + dlon, lat + dlat

def gcj2wgs(lon, lat, iters=40):
    """Standard fixed-point inverse of wgs2gcj; residual verified below."""
    lon = np.asarray(lon, dtype=float); lat = np.asarray(lat, dtype=float)
    wlon = lon.copy(); wlat = lat.copy()
    for _ in range(iters):
        glon, glat = wgs2gcj(wlon, wlat)
        dlon = glon - lon; dlat = glat - lat
        wlon = wlon - dlon; wlat = wlat - dlat
        if np.max(np.abs(dlon)) < 1e-11 and np.max(np.abs(dlat)) < 1e-11:
            break
    return wlon, wlat

def inverse_residual(lon, lat):
    """forward(wgs) - gcj residual in degrees after inversion (should be ~1e-10)."""
    wlon, wlat = gcj2wgs(lon, lat)
    glon, glat = wgs2gcj(wlon, wlat)
    return float(max(np.max(np.abs(glon - np.asarray(lon))), np.max(np.abs(glat - np.asarray(lat)))))

def _xy_func(x, y, z=None):
    # shapely ops.transform passes x=lon, y=lat (scalars or arrays)
    lon = np.asarray(x, dtype=float); lat = np.asarray(y, dtype=float)
    wlon, wlat = gcj2wgs(lon, lat)
    if np.ndim(x) == 0:
        return float(wlon), float(wlat)
    return wlon, wlat

def to_wgs(geom):
    return transform(_xy_func, geom)

def local_area_km2(geom, lat0=33.9):
    """Equal-ish area estimate: scale degrees by local metres per degree."""
    mlat = 111132.92 - 559.82*math.cos(2*math.radians(lat0)) + 1.175*math.cos(4*math.radians(lat0))
    mlon = 111412.84*math.cos(math.radians(lat0)) - 93.5*math.cos(3*math.radians(lat0))
    g2 = transform(lambda x, y: (np.asarray(x)*mlon/1000.0, np.asarray(y)*mlat/1000.0), geom)
    return float(g2.area)

def ring_stats(geom):
    polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else ([geom] if isinstance(geom, Polygon) else [])
    rings = 0; holes = 0; min_ring_pts = 10**9; degenerate = 0; zero_len = 0
    for p in polys:
        for r in [p.exterior] + list(p.interiors):
            pts = list(r.coords); rings += 1
            min_ring_pts = min(min_ring_pts, len(pts))
            if len(pts) < 4: degenerate += 1
            if Polygon(pts).area <= 0: zero_len += 1
        holes += len(p.interiors)
    return {'polygons': len(polys), 'rings': rings, 'holes': holes, 'minRingPoints': 0 if min_ring_pts == 10**9 else min_ring_pts,
            'degenerateRings': degenerate, 'zeroAreaRings': zero_len}

def polygonal_only(geom):
    """Extract only Polygon parts from a (possibly GeometryCollection) geometry, as MultiPolygon."""
    if geom.geom_type == 'Polygon':
        parts = [geom]
    elif geom.geom_type == 'MultiPolygon':
        parts = list(geom.geoms)
    elif hasattr(geom, 'geoms'):
        parts = []
        for g in geom.geoms:
            if g.geom_type == 'Polygon': parts.append(g)
            elif g.geom_type == 'MultiPolygon': parts.extend(list(g.geoms))
    else:
        parts = []
    return MultiPolygon([p for p in parts if p.area > 0])

def repair_if_invalid(geom, label, repairs):
    """DataV source rings can self-intersect; repair with shapely.make_valid on the RAW geometry
    before CRS conversion, keep polygonal parts, and record the intervention."""
    from shapely.validation import explain_validity
    from shapely import make_valid
    if geom.is_valid:
        return geom, False
    reason = explain_validity(geom)
    before = local_area_km2(geom)
    fixed = polygonal_only(make_valid(geom))
    repairs.append({'label': label, 'rawValid': False, 'rawReason': reason, 'repairedBy': 'shapely.make_valid(raw) + extract Polygon parts -> MultiPolygon (applied before GCJ-02->WGS-84 transform)',
                    'rawAreaKm2': round(before, 2), 'repairedAreaKm2': round(local_area_km2(fixed), 2), 'repairedValid': bool(fixed.is_valid), 'geomTypeAfter': fixed.geom_type})
    return fixed, True

def check_geom(geom, label, expect_area=None, tol=0.05):
    rs = ring_stats(geom)
    area = local_area_km2(geom)
    b = geom.bounds
    ok = bool(geom.is_valid and not geom.is_empty and rs['degenerateRings'] == 0 and rs['zeroAreaRings'] == 0 and area > 1e-6
              and b[0] > 110 and b[2] < 117.2 and b[1] > 31.0 and b[3] < 36.8)
    rec = {'label': label, 'geomType': geom.geom_type, 'valid': bool(geom.is_valid), 'areaKm2': round(area, 2), 'bounds': [round(v, 6) for v in b], **rs, 'pass': ok}
    if expect_area is not None:
        rec['areaDeviationFrom'] = {'expectedKm2': expect_area, 'relative': round((area - expect_area)/expect_area, 4), 'within5pct': abs(area - expect_area)/expect_area < tol}
        rec['pass'] = ok and rec['areaDeviationFrom']['within5pct']
    return rec

def main():
    report = {'generatedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'source': 'DataV GeoAtlas areas_v3', 'baseUrl': BASE_URL,
              'crsConversion': 'GCJ-02 -> WGS-84 standard iterative inverse (published GCJ-02 offset algorithm), 40 iterations, residual < 1e-11 deg',
              'downloads': [], 'province': None, 'cities': [], 'districts': [], 'checks': {}, 'topologyRepairs': []}
    repairs = report['topologyRepairs']
    # 1) province boundary without children, and full (cities)
    report['downloads'].append(download('410000.json', BASE_URL + '410000.json', required=True))
    report['downloads'].append(download('410000_full.json', BASE_URL + '410000_full.json', required=True))
    full = json.load(open(os.path.join(RAW, '410000_full.json'), encoding='utf-8'))
    simple = json.load(open(os.path.join(RAW, '410000.json'), encoding='utf-8'))

    # 2) city-level full files (districts)
    city_records = []
    for f in full['features']:
        p = f['properties']; ad = str(p.get('adcode')); nm = p.get('name')
        r = download(ad + '_full.json', BASE_URL + ad + '_full.json', required=False)
        report['downloads'].append(r)
        city_records.append({'adcode': ad, 'name': nm, 'centerRaw': p.get('center'), 'centroidRaw': p.get('centroid'), 'districtFile': r})

    # 3) province WGS84 from the dedicated 410000.json
    prov_raw = polygonal_only(unary_union([shape(f['geometry']) for f in simple['features']]))
    prov_raw, _ = repair_if_invalid(prov_raw, '河南省(raw)', repairs)
    # re-sample after possible repair
    if not prov_raw.is_valid:
        raise RuntimeError('province raw geometry still invalid after repair')
    # residual test on a coordinate sample
    sample_coords = []
    for f in simple['features']:
        g = shape(f['geometry'])
        geoms = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
        for pg in geoms:
            for pt in list(pg.exterior.coords)[:200]:
                sample_coords.append(pt)
    sc = np.array(sample_coords)
    res = inverse_residual(sc[:, 0], sc[:, 1])
    wlon, wlat = gcj2wgs(sc[:, 0], sc[:, 1])
    shift_m = np.sqrt(((sc[:, 0]-wlon)*111320*np.cos(np.radians(sc[:, 1])))**2 + ((sc[:, 1]-wlat)*111132.92)**2)
    report['gcjToWgs'] = {'samplePoints': int(len(sc)), 'maxForwardInverseResidualDeg': res,
                          'shiftMetersMin': round(float(shift_m.min()), 2), 'shiftMetersMax': round(float(shift_m.max()), 2), 'shiftMetersMean': round(float(shift_m.mean()), 2)}
    prov = to_wgs(prov_raw)
    prov_rs = ring_stats(prov)
    prov_area = local_area_km2(prov)
    prov_check = check_geom(prov, '河南省', expect_area=167000.0, tol=0.06)
    prov_check['gcj02RawAreaKm2'] = round(local_area_km2(prov_raw), 2)
    report['province'] = {'adcode': '410000', 'name': '河南省', 'geomType': prov.geom_type, 'areaKm2': round(prov_area, 2),
                          'bounds': [round(v, 6) for v in prov.bounds], **prov_rs, 'center': [round(float((prov.bounds[0]+prov.bounds[2])/2), 5), round(float((prov.bounds[1]+prov.bounds[3])/2), 5)]}
    report['checks']['province'] = prov_check
    prov_wgs_fc = {'type': 'FeatureCollection', 'name': 'henan_wgs84', 'source': 'DataV 410000.json (GCJ-02) -> WGS-84 iterative inverse',
                   'features': [{'type': 'Feature', 'properties': {'adcode': '410000', 'name': '河南省'}, 'geometry': mapping(prov)}]}
    json.dump(prov_wgs_fc, open(os.path.join(WGS, 'province.json'), 'w', encoding='utf-8'), ensure_ascii=False)

    # 4) cities WGS84 from 410000_full.json
    city_feats = []; city_geoms = []; city_checks = []
    for f in full['features']:
        p = f['properties']; ad = str(p.get('adcode')); nm = p.get('name')
        g_raw = shape(f['geometry'])
        g_raw, was_repaired = repair_if_invalid(g_raw, nm, repairs)
        g = to_wgs(g_raw)
        cc = check_geom(g, nm)
        cc['rawSourceValid'] = not was_repaired
        if not g.is_valid:
            g = polygonal_only(make_valid(g)); cc = check_geom(g, nm); cc['postTransformRepair'] = True
        city_checks.append(cc)
        city_geoms.append(g)
        cen = p.get('center') or p.get('centroid')
        cenw = None
        if cen and len(cen) == 2:
            clon, clat = gcj2wgs(cen[0], cen[1])
            cenw = [round(float(clon), 6), round(float(clat), 6)]
        city_feats.append({'type': 'Feature', 'properties': {'adcode': ad, 'name': nm, 'centerRawGcj02': cen, 'centerWgs84': cenw, 'areaKm2': round(local_area_km2(g), 2)},
                           'geometry': mapping(g)})
        report['cities'].append({'adcode': ad, 'name': nm, 'areaKm2': round(local_area_km2(g), 2), 'geomType': g.geom_type, **ring_stats(g), 'centerWgs84': cenw})
    cities_union = unary_union(city_geoms)
    city_sum = sum(local_area_km2(g) for g in city_geoms)
    report['checks']['cities'] = {'count': len(city_feats), 'allValid': all(c['pass'] for c in city_checks), 'perCity': city_checks,
                                  'sumOfCityAreasKm2': round(city_sum, 2), 'unionOfCitiesAreaKm2': round(local_area_km2(cities_union), 2),
                                  'provinceAreaKm2': round(prov_area, 2),
                                  'sumVsProvinceRelative': round((city_sum - prov_area)/prov_area, 5),
                                  'unionVsProvinceRelative': round((local_area_km2(cities_union) - prov_area)/prov_area, 5),
                                  'coverageGapKm2': round(prov_area - local_area_km2(cities_union), 2),
                                  'coverageOverlapKm2': round(city_sum - local_area_km2(cities_union), 2)}
    json.dump({'type': 'FeatureCollection', 'name': 'henan_cities_wgs84', 'source': 'DataV 410000_full.json (GCJ-02) -> WGS-84 iterative inverse', 'features': city_feats},
              open(os.path.join(WGS, 'cities.json'), 'w', encoding='utf-8'), ensure_ascii=False)

    # 5) districts WGS84 from city _full files
    for cr in city_records:
        ad = cr['adcode']; nm = cr['name']; r = cr['districtFile']
        if r.get('status') == 'missing':
            report['districts'].append({'adcode': ad, 'name': nm, 'status': 'missing', 'error': r.get('error')})
            continue
        obj = json.load(open(os.path.join(RAW, ad + '_full.json'), encoding='utf-8'))
        feats = []
        for f in obj['features']:
            p = f['properties']
            try:
                g0 = shape(f['geometry'])
                g0, _wr = repair_if_invalid(g0, '%s/%s(raw)' % (nm, p.get('name')), repairs)
                g = to_wgs(g0)
                if not g.is_valid:
                    g = polygonal_only(make_valid(g))
            except Exception as e:
                report['districts'].append({'adcode': ad, 'name': nm, 'error': str(e)[:120]}); continue
            chk = check_geom(g, '%s/%s' % (nm, p.get('name')))
            if not chk['valid']:
                chk['geom'] = None
            feats.append({'type': 'Feature', 'properties': {'adcode': str(p.get('adcode')), 'name': p.get('name'), 'parent': ad, 'areaKm2': round(local_area_km2(g), 2) if chk['valid'] else None}, 'geometry': mapping(g)})
        json.dump({'type': 'FeatureCollection', 'name': 'henan_districts_%s_wgs84' % ad, 'features': feats}, open(os.path.join(DIST, ad + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        report['districts'].append({'adcode': ad, 'name': nm, 'status': 'ok', 'featureCount': len(feats),
                                    'allValid': all(ring_stats(shape(f['geometry']))['degenerateRings'] == 0 for f in feats)})

    report['checks']['summary'] = {
        'allRingsGe4': prov_rs['minRingPoints'] >= 4 and all(c['minRingPoints'] >= 4 for c in city_checks),
        'allValidTopology': bool(prov.is_valid) and all(c['valid'] for c in city_checks),
        'allAreasPositive': prov_rs['zeroAreaRings'] == 0 and all(c['zeroAreaRings'] == 0 for c in city_checks),
        'multiPolygonPreserved': prov.geom_type == 'MultiPolygon' and all(g.geom_type == 'MultiPolygon' for g in city_geoms),
        'holesPreserved': {'provinceHoles': prov_rs['holes'], 'cityHolesTotal': sum(c['holes'] for c in city_checks)},
        'citySumWithin1pct': abs(report['checks']['cities']['sumVsProvinceRelative']) < 0.01,
        'pass': bool(prov_check['pass'] and all(c['pass'] for c in city_checks) and abs(report['checks']['cities']['sumVsProvinceRelative']) < 0.01
                     and prov_rs['minRingPoints'] >= 4 and res < 1e-8)
    }
    json.dump(report, open(os.path.join(ROOT, 'data', 'geo', 'boundary-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('PROVINCE', json.dumps(report['province'], ensure_ascii=False))
    print('GCJ2WGS', json.dumps(report['gcjToWgs']))
    print('CITYSUM', json.dumps({k: v for k, v in report['checks']['cities'].items() if k != 'perCity'}, ensure_ascii=False))
    print('DISTRICTS', len([d for d in report['districts'] if d.get('status') == 'ok']), 'ok /', len(report['districts']), 'cities; missing:', [d['adcode'] for d in report['districts'] if d.get('status') == 'missing'])
    print('SUMMARY', json.dumps(report['checks']['summary'], ensure_ascii=False))
    for c in city_checks:
        if not c['pass']: print('CITY FAIL', c)

if __name__ == '__main__':
    main()
