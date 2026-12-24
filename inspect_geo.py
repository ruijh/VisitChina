import json
from pathlib import Path
names=['成都市','兰州市','合作市','敦煌市','嘉峪关市']
for prov in ['sichuan','gansu']:
    p=Path(r'E:\3D地图')/(prov+'-guide')/'data'/'geo'
    print('PROJECT',prov)
    for layer in ['place','water']:
        f=json.loads((p/('osm_'+layer+'.json')).read_text(encoding='utf-8'))['features']
        print(layer,[(x['type'],str(x['geometry'])[:120]) for x in f[:2]])
        if layer=='place':
            rows=[x for x in f if x['props'].get('name') in names or x['props'].get('name:zh') in names]
            for x in rows[:6]:print('CITY',x['props'].get('name'),x['type'],x['geometry'])