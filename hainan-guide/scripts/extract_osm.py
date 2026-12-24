# -*- coding: utf-8 -*-
"""Decode OpenFreeMap z10 MVT tiles -> WGS84 layers clipped to Hainan province boundary.
Global tile coordinates: gx = tx*extent + px ; gy = ty*extent + (extent - py)  (decoder y is bottom-up)
lon = gx/(extent*2^z)*360 - 180 ; lat = deg(atan(sinh(pi*(1 - 2*gy/(extent*2^z)))))
"""
import os, sys, json, math, time, collections
import mapbox_vector_tile as mvt
import numpy as np
from shapely.geometry import shape, mapping, Polygon, MultiPolygon, LineString, MultiLineString, Point, GeometryCollection
from shapely.ops import transform, unary_union
from shapely import make_valid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo')
OSM = os.path.join(GEO, 'osm')
TILES = os.path.join(OSM, 'tiles')
WANT = ['place', 'water', 'waterway', 'water_name', 'mountain_peak', 'park']
MAN = json.load(open(os.path.join(OSM, 'tiles_manifest.json'), encoding='utf-8'))
Z = MAN['zoom']
N = 1 << Z
PROV = shape(json.load(open(os.path.join(GEO, 'hainan_outline_wgs84.json'), encoding='utf-8'))['features'][0]['geometry'])
CLIP_BUFFER_DEG = 0.002  # strict clip: 2 km? no: ~220 m beyond province boundary
PROV_BUF = PROV.buffer(CLIP_BUFFER_DEG)
KM_LNG = 111.32 * math.cos(math.radians(19.2))
KM_LAT = 110.574

def tile_slices(t):
    x, y = t['x'], t['y']
    fp = os.path.join(TILES, str(Z), str(x), '%d.pbf' % y)
    if not os.path.exists(fp) or os.path.getsize(fp) == 0:
        return None
    return open(fp, 'rb').read()

def read_tile(t):
    b = tile_slices(t)
    if b is None: return {}
    return mvt.decode(b)

def to_lonlat(t, ext, px, py):
    gx = t['x'] * ext + px
    gy = t['y'] * ext + (ext - py)
    lon = gx / (ext * N) * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * gy / (ext * N)))))
    return (lon, lat)

def tf(t, ext):
    # shapely 2.x ops.transform calls func(x_array, y_array)
    def f(x, y):
        gx = t['x'] * ext + np.asarray(x, dtype=np.float64)
        gy = t['y'] * ext + (ext - np.asarray(y, dtype=np.float64))
        lon = gx / (ext * N) * 360.0 - 180.0
        lat = np.degrees(np.arctan(np.sinh(np.pi * (1.0 - 2.0 * gy / (ext * N)))))
        return lon, lat
    return f

def survey():
    layers = {k: {'tilesPresent': 0, 'rawFeatures': 0, 'geomTypes': collections.Counter(), 'nameCount': 0, 'sampleNames': []} for k in WANT}
    tile_layer = collections.Counter()
    empty = 0
    for t in MAN['tiles']:
        d = read_tile(t)
        if not d: empty += 1; continue
        for k in d: tile_layer[k] += 1
        for k in WANT:
            if k in d:
                L = layers[k]; L['tilesPresent'] += 1
                for f in d[k]['features']:
                    L['rawFeatures'] += 1
                    L['geomTypes'][f['geometry']['type']] += 1
                    nm = f['properties'].get('name')
                    if nm:
                        L['nameCount'] += 1
                        if len(L['sampleNames']) < 12: L['sampleNames'].append(nm)
    out = {'tiles': len(MAN['tiles']), 'emptyOrMissingTiles': empty, 'tileLayerPresence': dict(tile_layer),
           'layers': {k: {'tilesPresent': v['tilesPresent'], 'rawFeatures': v['rawFeatures'], 'geomTypes': dict(v['geomTypes']), 'nameCount': v['nameCount'], 'sampleNames': v['sampleNames']} for k, v in layers.items()}}
    json.dump(out, open(os.path.join(OSM, 'survey.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


PROP_KEYS = ['name', 'name:zh', 'name_en', 'name_int', 'name:latin', 'class', 'subclass', 'ele', 'ele_ft', 'rank', 'capital', 'type', 'protection_title', 'population', 'intermittent', 'brunnel', 'level', 'layer', 'iata']

def clean_props(p, layer):
    out = {}
    for k in PROP_KEYS:
        v = p.get(k)
        if v is None or v == '': continue
        if isinstance(v, float) and v.is_integer(): v = int(v)
        if isinstance(v, (dict, list)): continue
        out[k] = v
    return out

def area_km2(g):
    if g.is_empty: return 0.0
    c = g.representative_point()
    return g.area * (111.32 * math.cos(math.radians(c.y))) * 110.574

def round_coords(coords, nd=5):
    return [[round(c[0], nd), round(c[1], nd)] for c in coords]

def rings_of(g):
    if g.geom_type == 'Polygon':
        return [round_coords(g.exterior.coords)] + [round_coords(r.coords) for r in g.interiors]
    return None

PLACE_CLASSES = {'city', 'town', 'village', 'county', 'state', 'province', 'suburb', 'hamlet', 'quarter', 'neighbourhood'}
LIMITS = {
    'place': dict(place_classes=PLACE_CLASSES),
    'water': dict(min_area_km2=0.02, simplify=0.00035),
    'waterway': dict(min_len_km=1.0, simplify=0.0004),
    'water_name': dict(),
    'mountain_peak': dict(buffer=0.004),
    'park': dict(min_area_km2=0.3, simplify=0.0006),
}

def extract():
    t0 = time.time()
    out_feats = {k: [] for k in WANT}
    stats = {k: {'tilesWithLayer': 0, 'rawFeatures': 0, 'rawOutsideProvince': 0, 'kept': 0, 'filteredOut': 0, 'invalidRepaired': 0, 'emptyAfterClip': 0,
                 'geomTypes': collections.Counter(), 'outOfProvinceResidue': 0, 'sampleNames': []} for k in WANT}
    per_tile_layers = collections.Counter()
    seen_keys = set()
    def is_dup(layer, f):
        key = (layer, f['type'], f['rings'][0][0][0], f['rings'][0][0][1], len(f['rings'][0]), f['props'].get('name'), f['props'].get('class'), f['props'].get('ele'))
        if key in seen_keys: return True
        seen_keys.add(key); return False
    for ti, t in enumerate(MAN['tiles']):
        d = read_tile(t)
        if not d:
            continue
        for k in d: per_tile_layers[k] += 1
        for layer in WANT:
            if layer not in d: continue
            L = d[layer]; ext = L.get('extent', 4096); st = stats[layer]
            st['tilesWithLayer'] += 1
            for f in L['features']:
                st['rawFeatures'] += 1
                geom = f['geometry']; props = f['properties']
                try:
                    g = shape({'type': geom['type'], 'coordinates': geom['coordinates']})
                    g = transform(tf(t, ext), g)
                except Exception as e:
                    st.setdefault('transformErrors', 0); st['transformErrors'] += 1
                    st['filteredOut'] += 1; continue
                if not g.is_valid:
                    g = make_valid(g); st['invalidRepaired'] += 1
                    parts = [q for q in (g.geoms if hasattr(g, 'geoms') else [g]) if q.geom_type in ('Polygon', 'MultiPolygon', 'LineString', 'MultiLineString', 'Point', 'MultiPoint')]
                    if not parts:
                        st['emptyAfterClip'] += 1; continue
                    g = unary_union(parts)
                # quick reject if entirely outside province buffer
                if layer == 'mountain_peak':
                    tol = LIMITS[layer]['buffer']
                    if not PROV.buffer(tol).intersects(g):
                        st['rawOutsideProvince'] += 1; st['filteredOut'] += 1; continue
                    inside = g.intersection(PROV.buffer(tol))
                    if inside.is_empty:
                        st['rawOutsideProvince'] += 1; st['filteredOut'] += 1; st['emptyAfterClip'] += 1; continue
                    pts = [inside] if inside.geom_type == 'Point' else [q for q in getattr(inside, 'geoms', []) if q.geom_type == 'Point']
                    for q in pts:
                        if q.is_empty: continue
                        p = clean_props(props, layer)
                        rec = {'type': 1, 'props': p, 'rings': [[[round(q.x, 5), round(q.y, 5)]]], 'tile': [t['x'], t['y']]}
                        if is_dup(layer, rec): st['deduped'] = st.get('deduped', 0) + 1; continue
                        out_feats[layer].append(rec)
                        st['kept'] += 1; st['geomTypes']['Point'] += 1
                        if p.get('name') and len(st['sampleNames']) < 10: st['sampleNames'].append(p['name'])
                    continue
                # other layers
                if not PROV_BUF.intersects(g):
                    st['rawOutsideProvince'] += 1; st['filteredOut'] += 1; continue
                if layer == 'place':
                    if props.get('class') not in PLACE_CLASSES:
                        st['filteredOut'] += 1; continue
                    if not PROV_BUF.contains(g):
                        st['rawOutsideProvince'] += 1; st['filteredOut'] += 1; continue
                    p = clean_props(props, layer)
                    if not p.get('name'):
                        st['filteredOut'] += 1; continue
                    rec = {'type': 1, 'props': p, 'rings': [[[round(g.x, 5), round(g.y, 5)]]], 'tile': [t['x'], t['y']]}
                    if is_dup(layer, rec): st['deduped'] = st.get('deduped', 0) + 1; continue
                    out_feats[layer].append(rec)
                    st['kept'] += 1; st['geomTypes']['Point'] += 1
                    continue
                if layer == 'water_name':
                    if not PROV_BUF.contains(g):
                        st['rawOutsideProvince'] += 1; st['filteredOut'] += 1; continue
                    p = clean_props(props, layer)
                    if not p.get('name'):
                        st['filteredOut'] += 1; continue
                    if g.geom_type == 'Point':
                        rec = {'type': 1, 'props': p, 'rings': [[[round(g.x, 5), round(g.y, 5)]]], 'tile': [t['x'], t['y']]}
                        if is_dup(layer, rec): st['deduped'] = st.get('deduped', 0) + 1; continue
                        out_feats[layer].append(rec)
                        st['kept'] += 1; st['geomTypes']['Point'] += 1
                    else:
                        gs = [g] if g.geom_type == 'LineString' else [q for q in g.geoms if q.geom_type == 'LineString']
                        for q in gs:
                            if q.length * KM_LAT < 0.2: continue
                            rec = {'type': 2, 'props': p, 'rings': [round_coords(q.coords)], 'tile': [t['x'], t['y']]}
                            if is_dup(layer, rec): st['deduped'] = st.get('deduped', 0) + 1; continue
                            out_feats[layer].append(rec)
                            st['geomTypes']['LineString'] += 1; st['kept'] += 1
                    continue
                clipped = g.intersection(PROV_BUF)
                if clipped.is_empty:
                    st['emptyAfterClip'] += 1; st['filteredOut'] += 1; continue
                p = clean_props(props, layer)
                if layer == 'waterway':
                    if not p.get('name'):
                        st['filteredOut'] += 1; continue
                    gs = [clipped] if clipped.geom_type == 'LineString' else [q for q in getattr(clipped, 'geoms', []) if q.geom_type == 'LineString']
                    added = 0
                    for q in gs:
                        if q.length * KM_LAT < LIMITS[layer]['min_len_km']: continue
                        qs = q.simplify(LIMITS[layer]['simplify'], preserve_topology=True)
                        if qs.is_empty or qs.geom_type != 'LineString': qs = q
                        rec = {'type': 2, 'props': p, 'rings': [round_coords(qs.coords)], 'tile': [t['x'], t['y']]}
                        if is_dup(layer, rec): st['deduped'] = st.get('deduped', 0) + 1; continue
                        out_feats[layer].append(rec)
                        st['geomTypes']['LineString'] += 1; st['kept'] += 1; added += 1
                    if not added: st['filteredOut'] += 1
                    continue
                # polygons: water / park
                raw_polys = [clipped] if clipped.geom_type == 'Polygon' else [q for q in getattr(clipped, 'geoms', []) if q.geom_type == 'Polygon']
                added = 0
                for q in raw_polys:
                    a = area_km2(q)
                    if a < LIMITS[layer]['min_area_km2']: continue
                    if layer == 'park' and not p.get('name') and a < 1.0: continue
                    qs = q.simplify(LIMITS[layer]['simplify'], preserve_topology=True)
                    if qs.is_empty or qs.geom_type != 'Polygon': qs = q
                    if not qs.is_valid:
                        st['invalidRepaired'] += 1
                        qs = make_valid(qs)
                        cand = [qs] if qs.geom_type == 'Polygon' else [x for x in getattr(qs, 'geoms', []) if x.geom_type == 'Polygon']
                        cand = [x for x in cand if x.is_valid and x.area > 0]
                        if not cand: continue
                        qs = max(cand, key=lambda x: x.area)
                    rings = rings_of(qs)
                    if not rings or len(rings[0]) < 4: continue
                    rec = {'type': 3, 'props': p, 'rings': rings, 'tile': [t['x'], t['y']]}
                    if is_dup(layer, rec): st['deduped'] = st.get('deduped', 0) + 1; continue
                    out_feats[layer].append(rec)
                    st['geomTypes']['Polygon'] += 1; st['kept'] += 1; added += 1
                if not added: st['filteredOut'] += 1
        if (ti + 1) % 40 == 0:
            print('progress', ti + 1, '/', len(MAN['tiles']), round(time.time() - t0, 1), 's', flush=True)

    report = {'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'source': {'tilejsonUrl': MAN['tilejsonUrl'], 'template': MAN['template'], 'release': MAN['release'], 'tilejsonSha256': MAN['tilejsonSha256'], 'zoom': Z, 'tileCount': MAN['tileCount']},
              'method': 'OpenFreeMap/OpenMapTiles MVT decoded with mapbox_vector_tile; global tile coords gx=tx*extent+px, gy=ty*extent+(extent-py); lon=gx/(extent*2^z)*360-180; lat=deg(atan(sinh(pi*(1-2*gy/(extent*2^z))))) ; clipped to DataV province outline (WGS84) buffer 0.002deg (mountain_peak 0.004deg); validity checked with shapely',
              'criteria': {'place': 'class in %s, named, strictly inside province buffer' % sorted(PLACE_CLASSES), 'water': 'polygon area>=0.02 km2 after clip, simplify 0.00035', 'waterway': 'named, clipped length>=1.0 km, simplify 0.0004', 'water_name': 'inside province buffer, line length>=0.2 km', 'mountain_peak': 'point inside province buffer 0.004deg', 'park': 'polygon area>=0.3 km2 (unnamed needs >=1.0 km2), simplify 0.0006'},
              'tileLayerPresence': dict(per_tile_layers), 'missingLayersInTilejson': [], 'layers': {}, 'outOfProvinceResidue': 0, 'elapsedSec': round(time.time() - t0, 1)}
    for layer in WANT:
        feats = out_feats[layer]
        st = stats[layer]
        # strict residue check: every kept coordinate/or its geometry must be within province buffer
        outside = 0
        for f in feats:
            for ring in f['rings']:
                for c in ring:
                    if not PROV_BUF.contains(Point(c[0], c[1])):
                        outside += 1
        st['outOfProvinceResidue'] = outside
        report['outOfProvinceResidue'] += outside
        out = {'layer': layer, 'source': 'OpenFreeMap planet release ' + MAN['release'] + ' (OpenMapTiles schema, © OpenStreetMap contributors, ODbL)', 'zoom': Z, 'tileCount': MAN['tileCount'], 'extent': 4096,
               'transform': 'gx=tx*extent+px; gy=ty*extent+(extent-py); lon=gx/(extent*2^z)*360-180; lat=deg(atan(sinh(pi*(1-2*gy/(extent*2^z)))))',
               'featureCount': len(feats), 'features': feats}
        fp = os.path.join(GEO, 'osm_%s.json' % layer)
        json.dump(out, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        report['layers'][layer] = {**{k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in st.items()}, 'file': 'osm_%s.json' % layer, 'bytes': os.path.getsize(fp), 'featureCount': len(feats)}
        print(layer, 'raw', st['rawFeatures'], 'kept', len(feats), 'outProv', st['rawOutsideProvince'], 'filtered', st['filteredOut'], 'residue', outside, 'bytes', os.path.getsize(fp), 'samples', st['sampleNames'][:6])
    json.dump(report, open(os.path.join(GEO, 'osm_extract_report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DONE', round(time.time() - t0, 1), 's; residue total', report['outOfProvinceResidue'])

if __name__ == '__main__':
    if sys.argv[1] == 'survey': survey()
    elif sys.argv[1] == 'extract': extract()
