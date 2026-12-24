# -*- coding: utf-8 -*-
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from shapely.geometry import shape, mapping
from shapely.validation import explain_validity
from shapely import make_valid
from shapely.ops import unary_union
from geo_boundary import to_wgs, RAW, local_area_km2
full = json.load(open(os.path.join(RAW, '410000_full.json'), encoding='utf-8'))
for f in full['features']:
    nm = f['properties']['name']
    raw = shape(f['geometry'])
    if not raw.is_valid or nm in ('许昌市','三门峡市','信阳市'):
        w = to_wgs(raw)
        fixed = make_valid(raw)
        print(nm, 'RAW valid:', raw.is_valid, explain_validity(raw)[:100])
        print('   WGS valid:', w.is_valid, explain_validity(w)[:100])
        print('   make_valid(raw):', fixed.geom_type, 'valid', fixed.is_valid, 'area', round(local_area_km2(fixed),2), 'vs raw', round(local_area_km2(raw),2))
        # check duplicate consecutive points in raw
        for p in (raw.geoms if raw.geom_type=='MultiPolygon' else [raw]):
            pts = list(p.exterior.coords)
            dup = sum(1 for a,b in zip(pts, pts[1:]) if a==b)
            print('   ring pts', len(pts), 'dup consecutive', dup, 'first==last', pts[0]==pts[-1])
