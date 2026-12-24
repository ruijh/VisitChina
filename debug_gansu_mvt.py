# -*- coding: utf-8 -*-
import sys,json
from pathlib import Path
for prov in ['gansu']:
    root=Path(r'E:\3D地图')/(prov+'-guide')
    sys.path.insert(0,str(root/'data/geo/tools'))
    import extract_mvt as m
    records=json.loads((root/'data/geo/ofm/tiles.json').read_text(encoding='utf8'))['records']
    for rec in records[:1]:
        p=root/'data/geo/ofm'/str(rec['z'])/str(rec['x'])/(str(rec['y'])+'.pbf')
        body,layers=m.decode_tile(p.read_bytes())
        print('TILE',rec['z'],rec['x'],rec['y'])
        for layer in layers:
            if layer['name'] not in ('place','water_name'):continue
            print('LAYER',layer['name'],'extent',layer['extent'])
            for feature in layer['features'][:3]:
                f=m.feature(feature,layer,rec['z'],rec['x'],rec['y'])
                print('FEATURE',f['element_id'],f['type'],f['props'],f['geometry'],f['geometry_raw'])
                break
            break
        break
