# -*- coding: utf-8 -*-
"""Post-extraction audit & repair: per-layer clip tolerance residue check, geometry validity, class stats.
Repairs (make_valid) or drops invalid kept polygons and rewrites the layer file when changed."""
import os, json, collections, time
from shapely.geometry import shape, Point, Polygon, LineString
from shapely import make_valid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, 'data', 'geo')
PROV = shape(json.load(open(os.path.join(GEO, 'hainan_outline_wgs84.json'), encoding='utf-8'))['features'][0]['geometry'])
TOL_BY_LAYER = {'mountain_peak': 0.004 + 1e-4}
DEFAULT_TOL = 0.002 + 1e-4
rep = json.load(open(os.path.join(GEO, 'osm_extract_report.json'), encoding='utf-8'))
total_res = 0
for layer, meta in rep['layers'].items():
    fp = os.path.join(GEO, 'osm_' + layer + '.json')
    j = json.load(open(fp, encoding='utf-8'))
    feats = j['features']
    tol = TOL_BY_LAYER.get(layer, DEFAULT_TOL)
    repaired = dropped = 0
    kept = []
    for f in feats:
        if f['type'] == 3:
            try:
                g = Polygon(f['rings'][0], f['rings'][1:])
            except Exception:
                dropped += 1; continue
            if not g.is_valid or g.area <= 0:
                mv = make_valid(g)
                cand = [mv] if mv.geom_type == 'Polygon' else [x for x in getattr(mv, 'geoms', []) if x.geom_type == 'Polygon']
                cand = [x for x in cand if x.is_valid and x.area > 0]
                if not cand:
                    dropped += 1; continue
                g = max(cand, key=lambda x: x.area)
                rings = [[[round(c[0], 5), round(c[1], 5)] for c in g.exterior.coords]] + [[[round(c[0], 5), round(c[1], 5)] for c in r.coords] for r in g.interiors]
                if len(rings[0]) < 4: dropped += 1; continue
                f = dict(f, rings=rings); repaired += 1
        kept.append(f)
    res = 0; invalid = 0; classes = collections.Counter(); named = 0
    for f in kept:
        for ring in f['rings']:
            for c in ring:
                if PROV.distance(Point(c[0], c[1])) > tol: res += 1
        if f['props'].get('name'): named += 1
        if layer in ('place', 'water', 'waterway'): classes[f['props'].get('class')] += 1
        try:
            if f['type'] == 3:
                g = Polygon(f['rings'][0], f['rings'][1:])
                if not g.is_valid or g.area <= 0: invalid += 1
            elif f['type'] == 2:
                g = LineString(f['rings'][0])
                if not g.is_valid or g.length <= 0: invalid += 1
        except Exception:
            invalid += 1
    changed = (len(kept) != len(feats)) or repaired
    if changed:
        j['features'] = kept; j['featureCount'] = len(kept)
        json.dump(j, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    meta['outOfProvinceResidue'] = res
    meta['invalidKeptGeometries'] = invalid
    meta['repairedGeometries'] = repaired
    meta['droppedInvalid'] = dropped
    meta['namedFeatures'] = named
    meta['featureCount'] = len(kept)
    meta['bytes'] = os.path.getsize(fp)
    if classes: meta['classCounts'] = dict(classes.most_common(15))
    meta['residueToleranceDeg'] = tol
    total_res += res
    print(layer, 'features', len(kept), 'repaired', repaired, 'dropped', dropped, 'residue', res, 'invalid', invalid, 'classes', dict(classes.most_common(6)))
rep['outOfProvinceResidue'] = total_res
rep['residueMethod'] = 'All kept vertices checked: distance(vertex, Hainan province polygon) <= clip buffer + 1e-4 deg (0.0021 deg; mountain_peak 0.0041 deg); 0 means no province-external residue beyond the strict clip buffer.'
rep['auditedAt'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
rep['passed'] = total_res == 0 and all(m['invalidKeptGeometries'] == 0 for m in rep['layers'].values()) and all(m['featureCount'] > 0 for m in rep['layers'].values())
json.dump(rep, open(os.path.join(GEO, 'osm_extract_report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TOTAL RESIDUE', total_res, 'PASSED', rep['passed'])
