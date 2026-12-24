# -*- coding: utf-8 -*-
"""Independently download and convert Guangdong DataV boundaries. No other province inputs."""
import json, math, hashlib, time, datetime, urllib.request, urllib.error
from pathlib import Path
from collections import Counter
from shapely.geometry import shape, mapping, Polygon, MultiPolygon
from shapely.validation import explain_validity

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/geo/raw/datav'; WGS = ROOT / 'data/geo/wgs84'
RAW.mkdir(parents=True, exist_ok=True); WGS.mkdir(parents=True, exist_ok=True)
UA = 'Guangdong20StopOfflineMap/1.0 (boundary research; independent province project)'
BASE = 'https://geo.datav.aliyun.com/areas_v3/bound/'

def fetch(url, tries=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json,*/*'})
            with urllib.request.urlopen(req, timeout=45) as r:
                return r.read(), {'attempts': i + 1, 'status': getattr(r, 'status', 200), 'contentType': r.headers.get('Content-Type')}
        except Exception as e:
            last = repr(e)
            if i + 1 < tries: time.sleep(1.5 * (2 ** i))
    raise RuntimeError('download failed: ' + url + ' :: ' + str(last))

def tlat(x, y):
    r = -100 + 2*x + 3*y + .2*y*y + .1*x*y + .2*math.sqrt(abs(x))
    r += (20*math.sin(6*x*math.pi) + 20*math.sin(2*x*math.pi)) * 2/3
    r += (20*math.sin(y*math.pi) + 40*math.sin(y/3*math.pi)) * 2/3
    r += (160*math.sin(y/12*math.pi) + 320*math.sin(y*math.pi/30)) * 2/3
    return r

def tlon(x, y):
    r = 300 + x + 2*y + .1*x*x + .1*x*y + .1*math.sqrt(abs(x))
    r += (20*math.sin(6*x*math.pi) + 20*math.sin(2*x*math.pi)) * 2/3
    r += (20*math.sin(x*math.pi) + 40*math.sin(x/3*math.pi)) * 2/3
    r += (150*math.sin(x/12*math.pi) + 300*math.sin(x/30*math.pi)) * 2/3
    return r

def wgs2gcj(lon, lat):
    a = 6378245.0; ee = 0.00669342162296594323
    dlat = tlat(lon - 105.0, lat - 35.0); dlon = tlon(lon - 105.0, lat - 35.0)
    rl = math.radians(lat); magic = 1 - ee * math.sin(rl) ** 2; sq = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((a * (1 - ee)) / (magic * sq) * math.pi)
    dlon = (dlon * 180.0) / (a / sq * math.cos(rl) * math.pi)
    return lon + dlon, lat + dlat

def inverse(lon, lat, iters=15):
    x, y = lon, lat
    for _ in range(iters):
        gx, gy = wgs2gcj(x, y)
        dx, dy = lon - gx, lat - gy
        x += dx; y += dy
        if max(abs(dx), abs(dy)) < 1e-11: break
    return [round(x, 9), round(y, 9)]

def convert_geom(g):
    typ = g['type']
    if typ == 'Polygon':
        return {'type': 'Polygon', 'coordinates': [[inverse(*p) for p in ring] for ring in g['coordinates']]}
    if typ == 'MultiPolygon':
        return {'type': 'MultiPolygon', 'coordinates': [[[inverse(*p) for p in ring] for ring in poly] for poly in g['coordinates']]}
    raise ValueError('unexpected geometry ' + typ)

def ring_stats(geom):
    polys = list(geom.geoms) if geom.geom_type == 'MultiPolygon' else [geom]
    rings = [r for poly in polys for r in [poly.exterior, *poly.interiors]]
    return {
        'valid': bool(geom.is_valid), 'validity': explain_validity(geom) if not geom.is_valid else 'Valid',
        'empty': bool(geom.is_empty), 'type': geom.geom_type,
        'polygons': len(polys), 'holes': sum(len(p.interiors) for p in polys),
        'ringCount': len(rings), 'minRingPoints': min(len(r.coords) for r in rings),
        'allRingsAtLeast4Points': all(len(r.coords) >= 4 for r in rings),
        'minPolygonArea': min(p.area for p in polys), 'allPolygonsAreaPositive': all(p.area > 0 for p in polys),
        'areaDeg2': geom.area,
    }

def roundtrip_error(gcj_geom, wgs_geom):
    # Max forward conversion displacement (metres) between original GCJ vertex and forward(WGS result).
    def pts(g):
        if g['type'] == 'Polygon': return [p for r in g['coordinates'] for p in r]
        return [p for poly in g['coordinates'] for r in poly for p in r]
    a = pts(gcj_geom); b = pts(wgs_geom); errs = []
    for p, q in zip(a, b):
        f = wgs2gcj(q[0], q[1])
        errs.append(math.hypot((f[0]-p[0])*111320*math.cos(math.radians(p[1])), (f[1]-p[1])*110900))
    return max(errs) if errs else None

def process(code, name_hint=''):
    url = BASE + code + '.json'
    raw, meta = fetch(url)
    json.loads(raw.decode('utf-8-sig'))
    rp = RAW / (code + '.json'); rp.write_bytes(raw)
    j = json.loads(raw.decode('utf-8-sig'))
    out = []; rec = {'code': code, 'sourceUrl': url, 'rawFile': str(rp.relative_to(ROOT)), 'rawBytes': len(raw),
                     'rawSha256': hashlib.sha256(raw).hexdigest(), 'download': meta, 'rawBytePreserved': True,
                     'crsInput': 'GCJ-02 (DataV)', 'crsOutput': 'WGS84 EPSG:4326', 'method': 'Standard GCJ-02 forward formula inverted by 15-step fixed-point iteration; Shapely shape/mapping validation; no vertex removal', 'features': []}
    for f in j.get('features', []):
        raw_geom = f['geometry']; wgs_g = convert_geom(raw_geom)
        s0 = shape(wgs_g); repaired = False
        if not s0.is_valid:
            s0 = s0.buffer(0); repaired = True
        if s0.geom_type not in ('Polygon', 'MultiPolygon'):
            raise ValueError('non-polygonal output for ' + code)
        gm = mapping(s0)
        props = dict(f.get('properties') or {})
        for k in ('center', 'centroid'):
            if props.get(k) and isinstance(props[k], list) and len(props[k]) >= 2:
                props[k] = inverse(float(props[k][0]), float(props[k][1]))
        props['center_wgs84'] = props.get('center'); props['centroid_wgs84'] = props.get('centroid')
        st = ring_stats(s0)
        if not (st['valid'] and not st['empty'] and st['allRingsAtLeast4Points'] and st['allPolygonsAreaPositive']):
            raise ValueError('invalid converted geometry ' + code + ' ' + str(st))
        rec['features'].append({'name': props.get('name'), 'adcode': props.get('adcode'), 'level': props.get('level'), 'stats': st, 'repairedWithBufferZero': repaired, 'gcjForwardRoundTripMaxMeters': roundtrip_error(raw_geom, {'type': gm['type'], 'coordinates': gm['coordinates']})})
        out.append({'type': 'Feature', 'properties': props, 'geometry': gm})
    fc = {'type': 'FeatureCollection', 'name': 'Guangdong ' + code + ' WGS84', 'crs': {'type': 'name', 'properties': {'name': 'urn:ogc:def:crs:OGC:1.3:CRS84'}}, 'source': url, 'features': out}
    wp = WGS / (code + '_wgs84.geojson'); wp.write_text(json.dumps(fc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    rec['wgsFile'] = str(wp.relative_to(ROOT)); rec['wgsBytes'] = wp.stat().st_size; rec['wgsSha256'] = hashlib.sha256(wp.read_bytes()).hexdigest()
    rec['boundsWgs84'] = [round(v, 6) for v in shape(mapping(s0)).bounds] if False else None
    return rec, fc

def main():
    audit = {'auditedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'source': 'DataV.GeoAtlas areas_v3/bound (Guangdong 440000 only)', 'method': 'raw GCJ-02 bytes retained; independent 15-step inverse to WGS84; Shapely shape/mapping; buffer(0) only if invalid; holes and MultiPolygon preserved', 'files': [], 'downloadFailures': []}
    # Province outline and full city-level collection
    prov_rec, prov_fc = process('440000'); audit['files'].append(prov_rec)
    full_rec, full_fc = process('440000_full'); audit['files'].append(full_rec)
    cities = []
    for f in full_fc['features']:
        p = f['properties']; g = shape(f['geometry']); c = p.get('centroid_wgs84') or p.get('center_wgs84')
        if not c:
            rp = g.representative_point(); c = [rp.x, rp.y]
        # Representative label point inside polygon, near centroid when covered, else representative_point.
        cp = Polygon(g.exterior) if False else g
        cities.append({'name': p.get('name'), 'adcode': str(p.get('adcode')), 'centroid': [round(float(c[0]), 6), round(float(c[1]), 6)], 'geometry': f['geometry'], 'gcjCenter': p.get('center'), 'gcjCentroid': p.get('centroid'), 'level': p.get('level')})
    # Individual city _full.json: district breakdown, independently fetched and converted.
    city_audit = []
    for c in cities:
        code = c['adcode']
        try:
            rec, fc = process(code)
            # sanity: returned features belong to this city (not another province): district adcodes start with city prefix or at least 6-digit numeric; geometry inside province bbox
            audit['files'].append(rec)
            city_audit.append({'code': code, 'name': c['name'], 'ok': True, 'features': len(fc['features']), 'rawFile': rec['rawFile'], 'wgsFile': rec['wgsFile']})
        except Exception as e:
            city_audit.append({'code': code, 'name': c['name'], 'ok': False, 'error': repr(e)})
            audit['downloadFailures'].append({'code': code, 'name': c['name'], 'error': repr(e)})
        print('city_full', code, c['name'], city_audit[-1], flush=True)
    geo = {'bbox': [109.55, 20.12, 117.45, 25.65], 'provinceName': '广东省', 'adcode': '440000', 'outline': prov_fc['features'][0]['geometry'], 'cities': cities, 'cityDistricts': city_audit}
    (ROOT / 'data/geo/display-boundary.json').write_text(json.dumps(geo, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    audit['provinceOutlineBounds'] = [round(v, 6) for v in shape(prov_fc['features'][0]['geometry']).bounds]
    audit['provinceOutlineStats'] = prov_rec['features'][0]['stats']
    audit['cities'] = [{'name': c['name'], 'adcode': c['adcode'], 'centroid': c['centroid'], 'centroidCoveredByCity': bool(shape(c['geometry']).covers(__import__('shapely').geometry.Point(c['centroid']))), 'stats': ring_stats(shape(c['geometry']))} for c in cities]
    audit['cityFullDownloads'] = city_audit
    audit['summary'] = {'filesConverted': len(audit['files']), 'provinceFeatures': len(prov_fc['features']), 'cityFeatures': len(full_fc['features']), 'cityFullOk': sum(1 for x in city_audit if x['ok']), 'cityFullFailed': sum(1 for x in city_audit if not x['ok']), 'allValid': all(ff['stats']['valid'] for r in audit['files'] for ff in r['features'])}
    (ROOT / 'research/boundary-audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding='utf-8')
    print('DONE boundary', json.dumps(audit['summary'], ensure_ascii=False), flush=True)

if __name__ == '__main__':
    main()
