# -*- coding: utf-8 -*-
"""Hainan DataV boundaries (raw GCJ-02 untouched) -> WGS-84 via standard iterative inverse of GCJ-02,
shapely shape/transform/mapping, preserving holes & MultiPolygon. Sansha (460300) far-sea island groups are kept
in raw bytes and audit, excluded from the Hainan Island map extent by island bbox clipping."""
import os, json, math, hashlib, time
from shapely.geometry import shape, mapping, Polygon, box
from shapely.ops import transform, unary_union
from shapely import make_valid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo'); RAW = os.path.join(GEO, 'raw'); OUT = os.path.join(GEO, 'cities_wgs84')
os.makedirs(OUT, exist_ok=True)
ISLAND_BBOX = box(108.30, 17.90, 111.40, 20.40)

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
    magic = 1 - ee * math.sin(radlat) ** 2; sq = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((a * (1 - ee)) / (magic * sq) * math.pi)
    dlon = (dlon * 180.0) / (a / sq * math.cos(radlat) * math.pi)
    return lon + dlon, lat + dlat
def gcj2wgs(lon, lat, iters=6):
    wlon, wlat = lon, lat
    for _ in range(iters):
        glon, glat = wgs2gcj(wlon, wlat); wlon += lon - glon; wlat += lat - glat
    return wlon, wlat
def conv_xy(x, y, z=None):
    lon, lat = gcj2wgs(x, y); return (round(lon, 6), round(lat, 6))
def sha(path): return hashlib.sha256(open(path, 'rb').read()).hexdigest()

def geom_area_km2(g):
    if g.is_empty: return 0.0
    polys = list(g.geoms) if g.geom_type == 'MultiPolygon' else ([g] if g.geom_type == 'Polygon' else [])
    total = 0.0
    for p in polys:
        c = p.representative_point(); total += p.area * (111.32 * math.cos(math.radians(c.y))) * 110.574
    return total
def polygon_parts(geom):
    out = []
    for g in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
        if g.geom_type == 'Polygon' and not g.is_empty: out.append(g)
        elif hasattr(g, 'geoms'): out.extend(polygon_parts(g))
    return out
def check_ring(coords):
    errs = []
    if len(coords) < 4: errs.append('ring_points_lt_4:%d' % len(coords))
    if tuple(coords[0]) != tuple(coords[-1]): errs.append('ring_not_closed')
    d = Polygon(coords)
    if not d.is_valid: errs.append('ring_invalid_topology')
    if abs(d.area) <= 1e-12: errs.append('ring_zero_area')
    return errs
def inspect(geom, label):
    errs, warnings = [], []
    polys = polygon_parts(geom)
    if not polys: errs.append('no_polygon_parts')
    holes = 0; verts = 0; rings = 0
    for pi, p in enumerate(polys):
        for ri, r in enumerate([p.exterior] + list(p.interiors)):
            rings += 1; verts += len(r.coords)
            if ri > 0: holes += 1
            e = check_ring(list(r.coords))
            if e:
                if e == ['ring_not_closed']: warnings.append('ring_autoclosed_by_shapely')
                else: errs.extend('%s[p%d r%d]:%s' % (label, pi, ri, x) for x in e)
    if not geom.is_valid: errs.append('geom_invalid_topology')
    if geom_area_km2(geom) <= 0.01: errs.append('geom_area_degenerate')
    return {'type': geom.geom_type, 'polygons': len(polys), 'rings': rings, 'holes': holes, 'vertices': verts,
            'valid': bool(geom.is_valid), 'area_km2': round(geom_area_km2(geom), 1), 'errors': errs, 'warnings': warnings,
            'bounds_wgs84': [round(v, 5) for v in geom.bounds]}

def only_polys(g):
    g = make_valid(g) if not g.is_valid else g
    parts = polygon_parts(g)
    return unary_union(parts).buffer(0) if parts else g

raw_outline = os.path.join(RAW, '460000.json'); raw_full = os.path.join(RAW, '460000_full.json')
raw_outline_gcj = shape(json.load(open(raw_outline, encoding='utf-8'))['features'][0]['geometry'])
full_j = json.load(open(raw_full, encoding='utf-8'))
out_j = json.load(open(raw_outline, encoding='utf-8'))
report = {'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
  'method': 'DataV GeoAtlas GCJ-02 raw bytes untouched; standard iterative GCJ-02->WGS-84 (6 iterations); shapely shape/transform/mapping; holes and MultiPolygon preserved; derived island extents clipped to Hainan Island bbox (108.30-111.40E, 17.90-20.40N)',
  'sources': {
    'province_outline': {'url': 'https://geo.datav.aliyun.com/areas_v3/bound/460000.json', 'rawFile': 'raw/460000.json', 'rawSha256': sha(raw_outline), 'rawBytes': os.path.getsize(raw_outline), 'coordSysRaw': 'GCJ-02'},
    'province_full': {'url': 'https://geo.datav.aliyun.com/areas_v3/bound/460000_full.json', 'rawFile': 'raw/460000_full.json', 'rawSha256': sha(raw_full), 'rawBytes': os.path.getsize(raw_full), 'coordSysRaw': 'GCJ-02'}},
  'rawOutline': {'gcjType': raw_outline_gcj.geom_type, 'gcjBounds': [round(v, 4) for v in raw_outline_gcj.bounds], 'gcjAreaKm2Approx': round(geom_area_km2(raw_outline_gcj), 1)},
  'province': {}, 'prefectures': [], 'excludedSansha': {}, 'checks': {}}

# province outline: raw -> WGS84, clip to island bbox
g_raw_wgs = transform(conv_xy, raw_outline_gcj)
if not g_raw_wgs.is_valid: g_raw_wgs = only_polys(g_raw_wgs)
g_island = only_polys(g_raw_wgs.intersection(ISLAND_BBOX))
pinfo = inspect(g_island, 'province'); pinfo.update({'name': '海南省', 'adcode': '460000', 'note': 'Hainan Island extent; Sansha far-sea groups excluded from island map extent (raw kept)'})
report['province'] = pinfo
print('province', pinfo['type'], 'polys', pinfo['polygons'], 'holes', pinfo['holes'], 'area', pinfo['area_km2'], 'bounds', pinfo['bounds_wgs84'], 'errs', pinfo['errors'][:3])

# prefectures from full: convert each; split Sansha
pref_features = []; excluded = []; all_valid = True
for f in full_j['features']:
    props = f['properties']; g_gcj_raw = shape(f['geometry'])
    g = transform(conv_xy, g_gcj_raw)
    if not g.is_valid: g = only_polys(g)
    if props.get('adcode') == '460300' or props.get('name') == '三沙市':
        excluded.append({'type': 'Feature', 'properties': {'name': props.get('name'), 'adcode': props.get('adcode'), 'reason': 'far-sea island groups outside Hainan Island map extent; raw preserved'}, 'geometry': mapping(g)})
        excluded.append({}); excluded.pop()
        # record stats
        report['excludedSansha'] = {'name': props.get('name'), 'adcode': props.get('adcode'), 'bounds_wgs84': [round(v, 4) for v in g.bounds], 'area_km2': round(geom_area_km2(g), 2), 'reason': 'Sansha far-sea groups lie outside Hainan Island bbox; excluded from island extent, raw bytes preserved'}
        continue
    info = inspect(g, props.get('name', '?'))
    info.update({'name': props.get('name'), 'adcode': props.get('adcode'), 'repaired': False})
    if info['errors']: all_valid = False
    report['prefectures'].append(info)
    pref_features.append({'type': 'Feature', 'properties': {'name': props.get('name'), 'adcode': props.get('adcode'), 'center_raw_gcj02': props.get('center')}, 'geometry': mapping(g)})
    print('  pref', props.get('adcode'), props.get('name'), info['type'], 'polys', info['polygons'], 'holes', info['holes'], 'area', info['area_km2'], 'valid', info['valid'])
json.dump(excluded, open(os.path.join(GEO, 'sansha_excluded_wgs84.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

prov_out = {'type': 'FeatureCollection', 'name': 'hainan_province_island_wgs84', 'source': report['sources']['province_outline'], 'conversion': report['method'], 'features': [{'type': 'Feature', 'properties': {'name': '海南省', 'adcode': '460000'}, 'geometry': mapping(g_island)}]}
json.dump(prov_out, open(os.path.join(GEO, 'hainan_outline_wgs84.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
full_out = {'type': 'FeatureCollection', 'name': 'hainan_cities_wgs84', 'source': report['sources']['province_full'], 'conversion': report['method'], 'features': pref_features}
json.dump(full_out, open(os.path.join(GEO, 'hainan_full_wgs84.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
os.makedirs(OUT, exist_ok=True)
json.dump(full_out, open(os.path.join(OUT, '460000_full_wgs84.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

pref_union = unary_union([only_polys(shape(f['geometry'])) for f in pref_features]).buffer(0)
pu_info = inspect(pref_union, 'prefectures_union')
report['prefecturesUnion'] = pu_info
union_vs_prov = geom_area_km2(pref_union.intersection(g_island))
sum_area = sum(p['area_km2'] for p in report['prefectures'])
union_symdiff = geom_area_km2(pref_union.symmetric_difference(g_island))
report['areaChecks'] = {'provinceIslandAreaKm2': pinfo['area_km2'], 'sumOfPrefectureAreasKm2': round(sum_area, 1), 'prefecturesUnionAreaKm2': pu_info['area_km2'],
  'unionIntersectProvinceKm2': round(union_vs_prov, 1), 'symmetricDifferenceKm2': round(union_symdiff, 2),
  'sumVsProvincePct': round((sum_area - pinfo['area_km2']) / pinfo['area_km2'] * 100, 3), 'unionVsProvincePct': round((pu_info['area_km2'] - pinfo['area_km2']) / pinfo['area_km2'] * 100, 3),
  'officialHainanIslandLandAreaRefKm2': 33900, 'provinceWithinReasonableRange': 31000 <= pinfo['area_km2'] <= 38500,
  'prefectureCount': len(report['prefectures']), 'prefectureCountExpected': 18, 'sanshaExcluded': True}
raw_types = {f['properties'].get('adcode'): shape(f['geometry']).geom_type for f in full_j['features']}
report['checks'] = {
  'allRingsAtLeast4Points': not any('ring_points_lt_4' in e for e in pinfo['errors']) and all(not any('ring_points_lt_4' in e for e in p['errors']) for p in report['prefectures']) and not any('ring_points_lt_4' in e for e in pu_info['errors']),
  'allTopologyValid': pinfo['valid'] and all(p['valid'] for p in report['prefectures']) and pu_info['valid'],
  'noDegenerateRings': not any(('ring_zero_area' in e or 'zero_area' in e or 'degenerate' in e) for p in report['prefectures'] + [pinfo, pu_info] for e in p['errors']),
  'holesPreservedCount': pinfo['holes'] + sum(p['holes'] for p in report['prefectures']),
  'multiPolygonPreserved': pinfo['type'] in ('Polygon', 'MultiPolygon') and all(p['type'] in ('Polygon', 'MultiPolygon') for p in report['prefectures']) and all(raw_types[p['adcode']] == p['type'] for p in report['prefectures']),
  'prefectureMultiPolygonCount': sum(1 for p in report['prefectures'] if p['type'] == 'MultiPolygon'),
  'areaReasonable': report['areaChecks']['provinceWithinReasonableRange'] and abs(report['areaChecks']['sumVsProvincePct']) < 1.0 and abs(report['areaChecks']['unionVsProvincePct']) < 1.0 and report['checks_count'] if False else (report['areaChecks']['provinceWithinReasonableRange'] and abs(report['areaChecks']['sumVsProvincePct']) < 1.0 and abs(report['areaChecks']['unionVsProvincePct']) < 1.0 and len(report['prefectures']) == 18),
  'unionCoversProvince': union_symdiff / pinfo['area_km2'] < 0.005,
  'noErrors': bool(all_valid and not pinfo['errors'] and not pu_info['errors'])}
report['passed'] = all([report['checks']['allRingsAtLeast4Points'], report['checks']['allTopologyValid'], report['checks']['noDegenerateRings'], report['checks']['areaReasonable'], report['checks']['noErrors'], report['checks']['unionCoversProvince']])
json.dump(report, open(os.path.join(GEO, 'boundary_audit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('CHECKS', json.dumps(report['checks'], ensure_ascii=False))
print('AREA', json.dumps(report['areaChecks'], ensure_ascii=False))
print('PASSED', report['passed'])
