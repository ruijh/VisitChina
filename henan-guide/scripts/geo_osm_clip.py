# -*- coding: utf-8 -*-
"""Clip decoded OpenFreeMap z10 WGS-84 features to Henan province (Shapely), simplify, build web vector data + report."""
import os, json, datetime, math
import numpy as np
from shapely.geometry import shape, mapping, Point, Polygon, MultiPolygon, LineString, MultiLineString, shape as mk_shape
from shapely import make_valid, contains_xy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OSM = os.path.join(ROOT, 'data', 'geo', 'osm'); NOW = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
prov = shape(json.load(open(os.path.join(ROOT, 'data', 'geo', 'datav', 'wgs84', 'province.json'), encoding='utf-8'))['features'][0]['geometry'])
PB = prov.bounds
raw = json.load(open(os.path.join(OSM, 'raw-extract.json'), encoding='utf-8'))
man = json.load(open(os.path.join(OSM, 'tiles-manifest.json'), encoding='utf-8'))
L = raw['layers']; R = {'generatedAt': NOW(), 'source': 'OpenFreeMap planet tiles (see planet-tilejson.json / tiles-manifest.json)', 'template': man['template'], 'zoom': 10,
  'clipGeometry': 'DataV 410000 WGS-84 province MultiPolygon', 'rawStats': raw['stats'].get('perLayer'), 'tilesOk': man.get('ok'), 'tilesEmpty': man.get('empty'), 'tilesFailed': man.get('failed'),
  'layers': {}, 'checks': {}}
r5 = lambda v: round(float(v), 5)
def cjk(s): return any('\u4e00' <= ch <= '\u9fff' for ch in (s or ''))
def zh_name(p):
    for k in ('name:zh', 'name:zh-Hans', 'name'):
        v = p.get(k)
        if v and cjk(v): return v
    return p.get('name') or p.get('name:en') or ''
def en_name(p): return p.get('name:en') or p.get('name:latin') or p.get('name') or ''

def rings_of(g):
    """list of polygons; each polygon = [outer, hole...] as coordinate arrays"""
    if g.is_empty: return []
    if g.geom_type == 'Polygon': return [[np.asarray(g.exterior.coords), *[np.asarray(r.coords) for r in g.interiors]]]
    if g.geom_type == 'MultiPolygon': return [[np.asarray(x.exterior.coords), *[np.asarray(r.coords) for r in x.interiors]] for x in g.geoms]
    if g.geom_type == 'GeometryCollection':
        out = []
        for x in g.geoms: out += rings_of(x)
        return out
    return []
def lines_of(g):
    if g.is_empty: return []
    if g.geom_type == 'LineString': return [np.asarray(g.coords)]
    if g.geom_type == 'MultiLineString': return [np.asarray(x.coords) for x in g.geoms]
    if g.geom_type == 'GeometryCollection':
        out = []
        for x in g.geoms: out += lines_of(x)
        return out
    return []
def points_of(g):
    if g.is_empty: return []
    if g.geom_type == 'Point': return [(g.x, g.y)]
    if g.geom_type == 'MultiPoint': return [(x.x, x.y) for x in g.geoms]
    if g.geom_type == 'GeometryCollection':
        out = []
        for x in g.geoms: out += points_of(x)
        return out
    return []
def polygonal(g):
    if g.geom_type in ('Polygon', 'MultiPolygon'): return g
    if g.geom_type == 'GeometryCollection':
        parts = [x for x in g.geoms if x.geom_type in ('Polygon', 'MultiPolygon')]
        if not parts: return Polygon()
        return parts[0] if len(parts) == 1 else MultiPolygon([p for x in parts for p in (x.geoms if x.geom_type == 'MultiPolygon' else [x])])
    return Polygon()
def lin(g):
    if g.geom_type in ('LineString', 'MultiLineString'): return g
    if g.geom_type == 'GeometryCollection':
        parts = [x for x in g.geoms if x.geom_type in ('LineString', 'MultiLineString')]
        if not parts: return LineString()
        return LineString([c for p in parts for c in (p.coords if p.geom_type == 'LineString' else [cc for q in p.geoms for cc in q.coords])])
    return LineString()

ok_all = True
# ---------- place ----------
places = []; dropped = 0
for f in L['place']:
    try: g = shape(f['g'])
    except Exception: dropped += 1; continue
    if g.geom_type != 'Point': continue
    if not prov.contains(g): dropped += 1; continue
    p = f['p']; cls = p.get('class') or ''
    if cls not in ('city', 'town', 'village', 'suburb', 'quarter', 'neighbourhood', 'hamlet', 'isolated_dwelling'): dropped += 1; continue
    n = zh_name(p); e = en_name(p)
    if not n: dropped += 1; continue
    places.append({'n': n, 'e': e if e != n else '', 'c': cls, 'r': int(p.get('rank') or 0), 'pop': int(p.get('population') or 0), 'cap': int(p.get('capital') or 2), 'lon': r5(g.x), 'lat': r5(g.y)})
# dedupe by name+rounded coord
seen = set(); pl2 = []
for q in places:
    k = (q['n'], round(q['lon'], 3), round(q['lat'], 3))
    if k in seen: continue
    seen.add(k); pl2.append(q)
prio = {'city': 0, 'town': 1, 'suburb': 2, 'quarter': 2, 'village': 3, 'neighbourhood': 4, 'hamlet': 4, 'isolated_dwelling': 5}
pl2.sort(key=lambda q: (prio.get(q['c'], 9), q['r'] if q['r'] > 0 else 99, -q['pop'], q['n']))
MAXP = 460
places_out = pl2[:MAXP]
all_places = pl2
R['layers']['place'] = {'raw': len(L['place']), 'inProvince': len(places), 'deduped': len(pl2), 'kept': len(places_out), 'dropped': dropped,
                        'byClassKept': {c: sum(1 for q in places_out if q['c'] == c) for c in sorted(set(q['c'] for q in places_out))},
                        'note': 'kept by priority class city>town>suburb/village>others, capped at %d for legibility; %d total deduped available' % (MAXP, len(pl2))}
# ---------- water (polygons) ----------
water = []; w_raw = len(L['water']); w_bad = 0; w_small = 0; w_holes = 0; w_rings_min = 10**9; w_area_total = 0.0
for f in L['water']:
    try: g = shape(f['g'])
    except Exception: w_bad += 1; continue
    try: g = polygonal(make_valid(g)).intersection(prov)
    except Exception: w_bad += 1; continue
    if g.is_empty: continue
    gs = polygonal(g)
    if gs.is_empty: continue
    gs = gs.simplify(0.0007, preserve_topology=True)
    polys = []
    for poly in ([*gs.geoms] if gs.geom_type == 'MultiPolygon' else [gs]):
        if poly.area < 3.0e-5 or not poly.is_valid: 
            if poly.area < 3.0e-5: w_small += 1
            continue
        rg = [[[r5(x), r5(y)] for x, y in np.asarray(poly.exterior.coords)]] + [[[r5(x), r5(y)] for x, y in np.asarray(h.coords)] for h in poly.interiors]
        w_rings_min = min(w_rings_min, len(rg[0])); w_holes += len(rg) - 1; w_area_total += poly.area
        for rr in rg:
            if len(rr) < 4: ok_all = False
        polys.append(rg)
    if not polys: continue
    p = f['p']; nm = zh_name(p); cls = p.get('class') or p.get('water') or ''
    water.append({'n': nm if nm != (p.get('name:en') or '') else (p.get('name') or nm), 'c': cls, 'poly': polys})
water.sort(key=lambda q: -sum(abs(poly[0][0][0]) * 0 + 1 for poly in q['poly']))
R['layers']['water'] = {'raw': w_raw, 'kept': len(water), 'invalidSource': w_bad, 'tinyDropped': w_small, 'totalHolesKept': w_holes, 'minOuterRingPoints': (0 if w_rings_min == 10**9 else w_rings_min),
                        'named': sum(1 for q in water if q['n']), 'areaDeg2AfterClipSimplify': round(w_area_total, 5), 'simplifyToleranceDeg': 0.0007, 'minAreaDeg2': 3.0e-5, 'crs': 'WGS-84 lon/lat'}
# ---------- waterway (lines) ----------
waterway = []; ww_raw = len(L['waterway']); ww_bad = 0; ww_short = 0; ww_pts = 0
for f in L['waterway']:
    try: g = shape(f['g'])
    except Exception: ww_bad += 1; continue
    g = lin(g)
    if g.is_empty: continue
    try: g = g.intersection(prov)
    except Exception: ww_bad += 1; continue
    g = lin(g)
    if g.is_empty: continue
    g = g.simplify(0.0007, preserve_topology=False)
    ls = []
    for ln in lines_of(g):
        if len(ln) < 2: continue
        arr = [[r5(x), r5(y)] for x, y in ln]
        # dedupe consecutive
        arr2 = [arr[0]]
        for q in arr[1:]:
            if q != arr2[-1]: arr2.append(q)
        if len(arr2) < 2: continue
        length = sum(math.hypot(arr2[i+1][0]-arr2[i][0], arr2[i+1][1]-arr2[i][1]) for i in range(len(arr2)-1))
        if length < 0.008: ww_short += 1; continue
        ls.append({'pts': arr2, 'len': length}); ww_pts += len(arr2)
    if not ls: continue
    p = f['p']; nm = zh_name(p)
    waterway.append({'n': nm, 'c': p.get('class') or '', 'lines': [x['pts'] for x in ls]})
R['layers']['waterway'] = {'raw': ww_raw, 'kept': len(waterway), 'invalidSource': ww_bad, 'shortDropped': ww_short, 'named': sum(1 for q in waterway if q['n']), 'totalPoints': ww_pts,
                           'byClass': {c: sum(1 for q in waterway if q['c'] == c) for c in sorted(set(q['c'] for q in waterway))}, 'simplifyToleranceDeg': 0.0007, 'minLengthDeg': 0.008}
# ---------- water_name ----------
wn = []; wn_raw = len(L['water_name']); wn_seen = set()
for f in L['water_name']:
    try: g = shape(f['g'])
    except Exception: continue
    pts = points_of(g)
    if not pts and g.geom_type in ('LineString', 'MultiLineString'):
        pts = [(g.interpolate(0.5, normalized=True).x, g.interpolate(0.5, normalized=True).y)]
    for (x, y) in pts:
        if not prov.contains(Point(x, y)): continue
        p = f['p']; nm = zh_name(p)
        if not nm or (nm, round(x, 2), round(y, 2)) in wn_seen: continue
        wn_seen.add((nm, round(x, 2), round(y, 2))); wn.append({'n': nm, 'e': en_name(p) if en_name(p) != nm else '', 'c': p.get('class') or '', 'lon': r5(x), 'lat': r5(y)})
wn.sort(key=lambda q: (q['c'] != 'lake', q['n'])); wn_kept = wn[:220]
R['layers']['water_name'] = {'raw': wn_raw, 'inProvinceDeduped': len(wn), 'kept': len(wn_kept), 'byClass': {c: sum(1 for q in wn if q['c'] == c) for c in sorted(set(q['c'] for q in wn))}}
# ---------- mountain_peak ----------
pk = []; pk_raw = len(L['mountain_peak']); pk_noname = 0; pk_seen = set()
for f in L['mountain_peak']:
    try: g = shape(f['g'])
    except Exception: continue
    if g.geom_type != 'Point' or not prov.contains(g): continue
    p = f['p']; nm = zh_name(p)
    if not nm or nm in pk_seen: pk_noname += 1; continue
    pk_seen.add(nm); ele = p.get('ele'); 
    try: ele = float(ele) if ele is not None else None
    except Exception: ele = None
    pk.append({'n': nm, 'e': en_name(p) if en_name(p) != nm else '', 'ele': ele, 'lon': r5(g.x), 'lat': r5(g.y)})
pk.sort(key=lambda q: -(q['ele'] or 0))
R['layers']['mountain_peak'] = {'raw': pk_raw, 'kept': len(pk), 'withoutNameOrDup': pk_noname, 'withElevation': sum(1 for q in pk if q['ele'] is not None), 'maxEle': max([q['ele'] or 0 for q in pk], default=None)}
# ---------- park ----------
park = []; pk2_raw = len(L['park']); pk2_small = 0
for f in L['park']:
    try: g = shape(f['g'])
    except Exception: continue
    try: g = polygonal(make_valid(g)).intersection(prov).simplify(0.0009, preserve_topology=True)
    except Exception: continue
    polys = []
    for poly in (g.geoms if g.geom_type == 'MultiPolygon' else ([g] if g.geom_type == 'Polygon' else [])):
        if poly.area < 6.0e-5 or not poly.is_valid: pk2_small += 1; continue
        rg = [[[r5(x), r5(y)] for x, y in np.asarray(poly.exterior.coords)]] + [[[r5(x), r5(y)] for x, y in np.asarray(h.coords)] for h in poly.interiors]
        for rr in rg:
            if len(rr) < 4: ok_all = False
        polys.append(rg)
    if not polys: continue
    p = f['p']; park.append({'n': zh_name(p), 'c': p.get('class') or '', 'poly': polys})
park.sort(key=lambda q: q['n'] == '')
R['layers']['park'] = {'raw': pk2_raw, 'kept': len(park), 'tinyDropped': pk2_small, 'named': sum(1 for q in park if q['n'])}
# ---------- checks ----------
allpts = np.array([[q['lon'], q['lat']] for q in places_out] + [[q['lon'], q['lat']] for q in wn_kept] + [[q['lon'], q['lat']] for q in pk], dtype=float)
inside_all = bool(contains_xy(prov, allpts[:, 0], allpts[:, 1]).all()) if len(allpts) else True
def coords_in_poly(layer, key):
    out_bad = 0; minx = 999; maxx = -999; miny = 999; maxy = -999
    for q in layer:
        for poly in q['poly']:
            for rr in poly:
                for (x, y) in rr:
                    if x < PB[0] - 0.02 or x > PB[2] + 0.02 or y < PB[1] - 0.02 or y > PB[3] + 0.02: out_bad += 1
                    minx = min(minx, x); maxx = max(maxx, x); miny = min(miny, y); maxy = max(maxy, y)
    return {'coordsOutsideProvinceBboxPlusTolerance': out_bad, 'bounds': [minx, miny, maxx, maxy] if maxx > -999 else None}
def coords_in_lines(layer):
    out_bad = 0; minx = 999; maxx = -999; miny = 999; maxy = -999
    for q in layer:
        for ln in q['lines']:
            for (x, y) in ln:
                if x < PB[0] - 0.02 or x > PB[2] + 0.02 or y < PB[1] - 0.02 or y > PB[3] + 0.02: out_bad += 1
                minx = min(minx, x); maxx = max(maxx, x); miny = min(miny, y); maxy = max(maxy, y)
    return {'coordsOutsideProvinceBboxPlusTolerance': out_bad, 'bounds': [minx, miny, maxx, maxy] if maxx > -999 else None}
R['checks'] = {'pointsInsideProvince': inside_all, 'water': coords_in_poly(water, 'poly'), 'park': coords_in_poly(park, 'poly'), 'waterway': coords_in_lines(waterway),
               'allRingsGe4Points': ok_all, 'provinceBounds': [r5(v) for v in PB],
               'foreignResidueRule': 'points strictly inside province polygon; polygons/lines intersected with province polygon; all output coords inside province bbox + 0.02 deg tolerance',
               'targetLayersAllObserved': {t: (raw['stats'].get('perLayer', {}).get(t, {}).get('fetched', 0) > 0) for t in ['place', 'water', 'waterway', 'water_name', 'mountain_peak', 'park']}}
R['checks']['pass'] = bool(inside_all and ok_all and R['checks']['water']['coordsOutsideProvinceBboxPlusTolerance'] == 0 and R['checks']['waterway']['coordsOutsideProvinceBboxPlusTolerance'] == 0 and R['checks']['park']['coordsOutsideProvinceBboxPlusTolerance'] == 0)
out = {'meta': {'generatedAt': NOW(), 'crs': 'WGS-84', 'source': 'OpenFreeMap planet ' + man['template'], 'attribution': man.get('tilejsonMeta', {}).get('attribution'),
                'place': places_out, 'placeExtra': [q for q in all_places[MAXP:] if q['c'] in ('city', 'town')], 'waterName': wn_kept, 'peak': pk},
       'water': water, 'waterway': waterway, 'park': park}
p_out = os.path.join(OSM, 'henan-osm.json'); json.dump(out, open(p_out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
R['output'] = {'file': 'data/geo/osm/henan-osm.json', 'bytes': os.path.getsize(p_out)}
json.dump(R, open(os.path.join(OSM, 'osm-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in R['layers'].items(): print('LAYER', k, json.dumps(v, ensure_ascii=False))
print('CHECKS', json.dumps(R['checks'], ensure_ascii=False))
print('OUTPUT bytes', R['output']['bytes'])
if not R['checks']['pass']: print('OSM CLIP CHECK FAILED')
