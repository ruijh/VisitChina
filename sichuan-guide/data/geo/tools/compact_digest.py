"""Print/lodge small digest of full physical inputs without mutating source files."""
import json
from collections import Counter,defaultdict
from pathlib import Path
from geo_utils import ROOT,load_json,sha256,write_json
with (ROOT/'osm_place.json').open('r',encoding='utf-8') as f:p=json.load(f)
seats=['成都市','自贡市','攀枝花市','泸州市','德阳市','绵阳市','广元市','遂宁市','内江市','乐山市','南充市','眉山市','宜宾市','广安市','达州市','雅安市','巴中市','资阳市','马尔康市','康定市','西昌市']
result=defaultdict(dict)
for ft in p['features']:
    props=ft['props']
    for name in seats:
        name_hit=props.get('name')==name
        special=props.get('name:zh')==name and props.get('class')=='city' and props.get('capital')==5
        if name_hit or special:
            result[name].setdefault('points',[]).append({'id':ft['element_id'],'geometry':ft['geometry'],'tile':ft['source_tile'],'source_name':props.get('name'),'capital':props.get('capital'),'class':props.get('class'),'rank':props.get('rank')})
with (ROOT/'osm_waterway.json').open('r',encoding='utf-8') as f:w=json.load(f)
rivers=Counter(ft['props']['name'] for ft in w['features'] if ft['props'].get('name') in ['金沙江','雅砻江','大渡河','岷江','沱江','嘉陵江','青衣江'])
result={'points_by_city_seat':dict(result),'waterway_name_occurrences':dict(rivers)}
write_json(ROOT/'research'/'coverage-digest.json',result)
print(json.dumps({k:{'n':len(v['points']),'unique_coordinates':sorted({tuple(pt['geometry']['coordinates']) for pt in v['points']})} for k,v in result['points_by_city_seat'].items()},ensure_ascii=False,indent=2))
print('rivers',json.dumps(result['waterway_name_occurrences'],ensure_ascii=False))
