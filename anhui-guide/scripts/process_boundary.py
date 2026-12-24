# -*- coding: utf-8 -*-
"""Convert Anhui DataV boundaries (raw GCJ-02, untouched) to WGS-84 using the standard iterative
inverse of GCJ-02, via shapely shape()/ops.transform()/mapping(). Preserve holes & MultiPolygon.
Validate rings, topology, areas and write derived WGS-84 files + audit report."""
import os, json, math, hashlib, time, sys
from shapely.geometry import shape, mapping, Polygon, MultiPolygon
from shapely.ops import transform, unary_union
from shapely import make_valid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo')
RAW = os.path.join(GEO, 'raw')
CRAW = os.path.join(GEO, 'cities_raw')
OUT = os.path.join(GEO, 'cities_wgs84')
os.makedirs(OUT, exist_ok=True)

def _tlat(x, y):
    r = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
    r += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    r += (20.0 * math.sin(y * math.pi) + 40.0 * math.sin(y / 3.0 * math.pi)) * 2.0 / 3.0
    r += (160.0 * math.sin(y / 12.0 * math.pi) + 320.0 * math.sin(y * math.pi / 30.0)) * 2.0 / 3.0
    return r

def _tlon(x, y):
    r = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
    r += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
    r += (20.0 * math.sin(x * math.pi) + 40.0 * math.sin(x / 3.0 * math.pi)) * 2.0 / 3.0
    r += (150.0 * math.sin(x / 12.0 * math.pi) + 300.0 * math.sin(x / 30.0 * math.pi)) * 2.0 / 3.0
    return r

def wgs2gcj(lon, lat):
    a, ee = 6378245.0, 0.00669342162296594323
    dlat, dlon = _tlat(lon - 105.0, lat - 35.0), _tlon(lon - 105.0, lat - 35.0)
    radlat = lat / 180.0 * math.pi
    magic = 1 - ee * math.sin(radlat) ** 2
    sq = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((a * (1 - ee)) / (magic * sq) * math.pi)
    dlon = (dlon * 180.0) / (a / sq * math.cos(radlat) * math.pi)
    return lon + dlon, lat + dlat

def gcj2wgs(lon, lat, iters=6):
    wlon, wlat = lon, lat
    for _ in range(iters):
        glon, glat = wgs2gcj(wlon, wlat)
        wlon += lon - glon
        wlat += lat - glat
    return wlon, wlat

def conv_xy(x, y, z=None):
    lon, lat = gcj2wgs(x, y)
    return (round(lon, 6), round(lat, 6))

def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()

def ring_area_km2(ring, lat_ref):
    pts = list(ring.coords)
    s = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0 * (111.32 * math.cos(math.radians(lat_ref))) * 110.574

def geom_area_km2(g):
    polys = list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
    total = 0.0
    for p in polys:
        c = p.representative_point()
        total += p.area * (111.32 * math.cos(math.radians(c.y))) * 110.574
    return total

def check_ring(coords, where):
    errs = []
    if len(coords) < 4: errs.append('ring_points_lt_4:%d' % len(coords))
    if tuple(coords[0]) != tuple(coords[-1]): errs.append('ring_not_closed')
    d = Polygon(coords)
    if not d.is_valid: errs.append('ring_invalid_topology')
    if abs(d.area) <= 1e-12: errs.append('ring_zero_area')
    return errs

def polygon_parts(geom):
    out = []
    for g in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
        if g.geom_type == 'Polygon' and not g.is_empty:
            out.append(g)
        elif hasattr(g, 'geoms'):
            out.extend(polygon_parts(g))
    return out


def inspect(geom, label):
    errs, warnings = [], []
    polys = polygon_parts(geom)
    if not polys: errs.append('no_polygon_parts')
    holes = 0; verts = 0; rings = 0
    for pi, p in enumerate(polys):
        for ri, r in enumerate([p.exterior] + list(p.interiors)):
            rings += 1; verts += len(r.coords)
            if ri > 0: holes += 1
            e = check_ring(list(r.coords), label)
            if e:
                if e == ['ring_not_closed']: warnings.append('ring_autoclosed_by_shapely')
                else: errs.extend('%s[p%d r%d]:%s' % (label, pi, ri, x) for x in e)
    if not geom.is_valid:
        errs.append('geom_invalid_topology')
    if geom_area_km2(geom) <= 0.01:
        errs.append('geom_area_degenerate')
    return {'type': geom.geom_type, 'polygons': len(polys), 'rings': rings, 'holes': holes, 'vertices': verts,
            'valid': bool(geom.is_valid), 'area_km2': round(geom_area_km2(geom), 1), 'errors': errs, 'warnings': warnings,
            'bounds_wgs84': [round(v, 5) for v in geom.bounds]}

raw_outline = os.path.join(RAW, '340000.json')
raw_full = os.path.join(RAW, '340000_full.json')
outline_j = json.load(open(raw_outline, encoding='utf-8'))
full_j = json.load(open(raw_full, encoding='utf-8'))

report = {
    'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
    'method': 'DataV GeoAtlas GCJ-02 raw bytes kept untouched; standard iterative GCJ-02->WGS-84 (6 iterations, error <1e-9 deg); shapely.geometry.shape -> shapely.ops.transform -> shapely.geometry.mapping; holes and MultiPolygon preserved',
    'sources': {
        'province_outline': {'url': 'https://geo.datav.aliyun.com/areas_v3/bound/340000.json', 'rawFile': 'raw/340000.json', 'rawSha256': sha(raw_outline), 'rawBytes': os.path.getsize(raw_outline), 'coordSysRaw': 'GCJ-02'},
        'province_full': {'url': 'https://geo.datav.aliyun.com/areas_v3/bound/340000_full.json', 'rawFile': 'raw/340000_full.json', 'rawSha256': sha(raw_full), 'rawBytes': os.path.getsize(raw_full), 'coordSysRaw': 'GCJ-02'},
    },
    'province': {}, 'prefectures': [], 'countyFiles': [],
}

# ---- province outline ----
ofeat = outline_j['features'][0]
g_raw_shape = shape(ofeat['geometry'])
print('raw outline type', g_raw_shape.geom_type, 'valid', g_raw_shape.is_valid)
g_wgs = transform(conv_xy, g_raw_shape)
if not g_wgs.is_valid:
    report['province']['repaired'] = True
    g_wgs = make_valid(g_wgs)
pinfo = inspect(g_wgs, 'province')
pinfo['name'] = ofeat['properties'].get('name')
pinfo['adcode'] = ofeat['properties'].get('adcode')
report['province'] = pinfo
print('province', pinfo['type'], 'polys', pinfo['polygons'], 'holes', pinfo['holes'], 'area km2', pinfo['area_km2'], 'errors', pinfo['errors'])
prov_out = {'type': 'FeatureCollection', 'name': 'anhui_province_wgs84', 'source': report['sources']['province_outline'],
            'conversion': report['method'], 'features': [{'type': 'Feature', 'properties': {'name': pinfo['name'], 'adcode': pinfo['adcode']}, 'geometry': mapping(g_wgs)}]}
json.dump(prov_out, open(os.path.join(GEO, 'anhui_outline_wgs84.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
prov_geom = g_wgs

# ---- prefecture-level cities from 340000_full.json ----
pref_features = []
all_valid = True
for f in full_j['features']:
    props = f['properties']
    g_gcj = shape(f['geometry'])
    g = transform(conv_xy, g_gcj)
    repaired = False
    if not g.is_valid:
        repaired = True
        g = make_valid(g)
        g = unary_union([q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type in ('Polygon', 'MultiPolygon')])
    info = inspect(g, props.get('name', '?'))
    info.update({'name': props.get('name'), 'adcode': props.get('adcode'), 'repaired': repaired})
    if info['errors']:
        all_valid = False
    report['prefectures'].append(info)
    pref_features.append({'type': 'Feature', 'properties': {'name': props.get('name'), 'adcode': props.get('adcode')}, 'geometry': mapping(g)})
    print('  pref', props.get('adcode'), props.get('name'), info['type'], 'polys', info['polygons'], 'holes', info['holes'], 'area', info['area_km2'], 'valid', info['valid'], 'err', info['errors'][:2])

full_out = {'type': 'FeatureCollection', 'name': 'anhui_prefectures_wgs84', 'source': report['sources']['province_full'], 'conversion': report['method'], 'features': pref_features}
json.dump(full_out, open(os.path.join(GEO, 'anhui_full_wgs84.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

pref_union = unary_union([shape(f['geometry']).buffer(0) for f in pref_features]).buffer(0)
pu_info = inspect(pref_union, 'prefectures_union')
report['prefecturesUnion'] = pu_info
sum_area = sum(p['area_km2'] for p in report['prefectures'])
report['areaChecks'] = {
    'provinceAreaKm2': report['province']['area_km2'],
    'sumOfPrefectureAreasKm2': round(sum_area, 1),
    'prefecturesUnionAreaKm2': pu_info['area_km2'],
    'sumVsProvincePct': round((sum_area - report['province']['area_km2']) / report['province']['area_km2'] * 100, 3),
    'unionVsProvincePct': round((pu_info['area_km2'] - report['province']['area_km2']) / report['province']['area_km2'] * 100, 3),
    'officialReferenceAreaKm2': 140140,
    'provinceWithinReasonableRange': 130000 <= report['province']['area_km2'] <= 150000,
    'prefectureCount': len(report['prefectures']),
    'prefectureCountExpected': 16,
}

# ---- county-level city files (validation only) ----
for fn in sorted(os.listdir(CRAW)):
    if not fn.endswith('_full.json'): continue
    fp = os.path.join(CRAW, fn)
    j = json.load(open(fp, encoding='utf-8'))
    feats = []
    errs = []
    for f in j.get('features', []):
        g_gcj = shape(f['geometry'])
        g = transform(conv_xy, g_gcj)
        if not g.is_valid:
            g = make_valid(g)
        info = inspect(g, str(f['properties'].get('name')))
        if info['errors']: errs.extend(info['errors'])
        feats.append({'type': 'Feature', 'properties': {'name': f['properties'].get('name'), 'adcode': f['properties'].get('adcode')}, 'geometry': mapping(g)})
    outp = os.path.join(OUT, fn)
    json.dump({'type': 'FeatureCollection', 'name': fn.replace('.json', '_wgs84'), 'source': {'url': 'https://geo.datav.aliyun.com/areas_v3/bound/' + fn, 'rawSha256': sha(fp)}, 'conversion': report['method'], 'features': feats}, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    report['countyFiles'].append({'file': 'cities_wgs84/' + fn, 'rawSha256': sha(fp), 'features': len(feats), 'errors': errs[:5], 'hasErrors': bool(errs)})
    if errs: all_valid = False

report['checks'] = {
    'allRingsAtLeast4Points': all(not any('ring_points_lt_4' in e for e in p['errors']) for p in report['prefectures']) and not any('ring_points_lt_4' in e for e in report['province']['errors']),
    'allTopologyValid': report['province']['valid'] and all(p['valid'] for p in report['prefectures']) and pu_info['valid'],
    'noDegenerateRings': not any('ring_zero_area' in e for e in report['prefectures'] + [report['province']] for _ in [0]) and not any('ring_zero_area' in e or 'zero_area' in e for p in report['prefectures'] for e in p['errors']),
    'holesPreservedCount': report['province']['holes'] + sum(p['holes'] for p in report['prefectures']),
    'multiPolygonPreserved': report['province']['type'] == outline_j['features'][0]['geometry']['type'] and sum(1 for p in report['prefectures'] if p['type'] == 'MultiPolygon') >= 1 and all(p['type'] in ('Polygon', 'MultiPolygon') for p in report['prefectures']),
    'rawVsWgsTypePreserved': all(shape(f['geometry']).geom_type == (next((p['type'] for p in report['prefectures'] if p['adcode'] == f['properties'].get('adcode')), None)) for f in full_j['features']),
    'prefectureMultiPolygonCount': sum(1 for p in report['prefectures'] if p['type'] == 'MultiPolygon'),
    'areaReasonable': report['areaChecks']['provinceWithinReasonableRange'] and abs(report['areaChecks']['sumVsProvincePct']) < 1.0 and report['areaChecks']['prefectureCount'] == 16,
    'noErrors': bool(all_valid and not report['province']['errors']),
}
report['passed'] = all([report['checks']['allRingsAtLeast4Points'], report['checks']['allTopologyValid'], report['checks']['noDegenerateRings'], report['checks']['areaReasonable'], report['checks']['noErrors']])
json.dump(report, open(os.path.join(GEO, 'boundary_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('CHECKS', report['checks'])
print('AREA', report['areaChecks'])
print('PASSED', report['passed'])
