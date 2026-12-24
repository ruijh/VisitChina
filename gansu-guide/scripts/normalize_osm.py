# -*- coding: utf-8 -*-
"""Canonicalize only this project's actually downloaded OSM WGS84 samples."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROVINCE = ROOT.name.removesuffix('-guide')
BBOX_UNUSED = {'sichuan': (96.3, 109.8, 25.0, 35.6), 'gansu': (91.0, 111.0, 31.4, 44.8)}[PROVINCE]
report = {'project': str(ROOT), 'layers': {}, 'issues': []}
for name in ('place','water','waterway','water_name','mountain_peak','park'):
    src = ROOT / 'data' / 'geo' / ('osm_'+name+'.json')
    doc = json.loads(src.read_text(encoding='utf-8-sig'))
    converted, bad = [], []
    for pos, f in enumerate(doc.get('features', [])):
        props = f.get('props', {})
        geom = f.get('geometry') or {}
        kind = f.get('type')
        coords = geom.get('coordinates') if isinstance(geom, dict) else None
        try:
            if isinstance(kind, int):
                rings = f.get('rings')
                if not rings and isinstance(geom,dict) and geom.get('type') == 'Point':
                    rings = [[coords]]
            elif kind == 'Point':
                kind, rings = 1, [[coords]]
            elif kind == 'MultiPoint':
                kind, rings = 1, [[c] for c in coords]
            elif kind == 'LineString':
                kind, rings = 2, [coords]
            elif kind == 'MultiLineString':
                kind, rings = 2, coords
            elif kind == 'Polygon':
                kind, rings = 3, coords
            elif kind == 'MultiPolygon':
                kind, rings = 3, [r for polygon in coords for r in polygon]
            else:
                raise ValueError('Unknown source geometry: '+str(kind))
            if not rings or kind not in (1,2,3):
                # 空白多边形是源层中无可用几何的要素，不属于要渲染的水面。
                continue
            for ring in rings:
                if not isinstance(ring,list): raise ValueError('Invalid ring')
                for coord in ring:
                    lon, lat = float(coord[0]), float(coord[1])
                    if not (-180 <= lon <= 180 and -85.2 <= lat <= 85.2):
                        raise ValueError('有效经纬度范围之外的值：'+str((lon,lat)))
            converted.append({'type':kind, 'rings':rings, 'props':props,
                'element_id':f.get('element_id'), 'source_layer':f.get('source_layer'),
                'source_tile':f.get('source_tile')})
        except Exception as err:
            if len(bad) < 10:bad.append(str(err))
    empty_shapes = len([row for row in converted if any(len(ring)==0 for ring in row['rings'])])
    if bad:
        raise RuntimeError(name+' 含不合规地理几何：'+repr(bad))
    report['layers'][name] = {'emptyRingRecords':empty_shapes}
    output = ROOT / 'data' / 'geo' / ('osm_map_'+name+'.json')
    output.write_text(json.dumps({'features':converted},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    report['layers'][name].update({'source':doc.get('source_release',doc.get('url','OSM OpenFreeMap')),'sourceFeatures':len(doc.get('features',[])), 'validFeatures':len(converted),'invalidSamples':bad,'output':str(output)})
print(json.dumps(report,ensure_ascii=False,indent=2))
(ROOT/'research'/'osm-canonical-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
if report['issues']:raise SystemExit(1)
