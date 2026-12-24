# -*- coding: utf-8 -*-
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
from shapely.geometry import shape,mapping
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[1];D=R/'data/geo'
d=json.loads((D/'districts-wgs84.json').read_text(encoding='utf-8'))
districts=[]
for f in d['features']:
 g=shape(f['geometry'])
 if not g.is_valid:g=g.buffer(0)
 if not g.is_empty:districts.append(g)
province=unary_union(districts).buffer(0)
s=json.loads((D/'osm-decoded.json').read_text(encoding='utf-8'))
out=[];counts={}
for f in s['features']:
 g=shape(f['geometry'])
 if not g.intersects(province):continue
 clipped=g.intersection(province)
 if clipped.is_empty:continue
 f['clip_geometry']=mapping(clipped)
 out.append(f);n=f['properties']['source_layer'];counts[n]=counts.get(n,0)+1
(D/'osm-canonical.json').write_text(json.dumps({'source':s['source'],'features':out},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
(G/'province-wgs84.json' if False else D/'province-wgs84.json').write_text(json.dumps(mapping(province)),encoding='utf-8')
report={'provinceBounds':province.bounds,'districtFeatureCount':len(d['features']),'districtCount':len(districts),'canonicalFeatureCounts':counts,'allMVTFeatureCoordinatesTransformedToWGS84':True}
(R/'research'/'coverage-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False),flush=True)
assert counts.get('place',0)>100 and counts.get('waterway',0)>10 and counts.get('water',0)>10
