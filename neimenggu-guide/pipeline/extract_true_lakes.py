from pathlib import Path
import json,sys
from shapely.geometry import shape,LineString
from shapely.ops import unary_union
import mapbox_vector_tile
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from pipeline.coordinate import tile_to_lng_lat
bound=unary_union([shape(f['geometry']) for f in json.loads((R/'data/boundary-wgs84.json').read_text(encoding='utf-8'))['features']])
out={}
for p in (R/'data/tiles/osm').rglob('*.pbf'):
 z,x,y=[int(v) for v in p.relative_to(R/'data/tiles/osm').with_suffix('').parts]
 try:d=mapbox_vector_tile.decode(p.read_bytes(),default_options={'y_coord_down':True})
 except Exception:continue
 if 'water_name' not in d:continue
 ext=d['water_name']['extent']
 for f in d['water_name']['features']:
  pr=f['properties'];name=pr.get('name') or pr.get('name:zh');g=f['geometry']
  if not name or g['type']!='LineString' or not any(t in name for t in ['湖','海','淖尔','泊']):continue
  cs=[tile_to_lng_lat(x+a/ext,y+b/ext,z) for a,b in g['coordinates']];line=LineString(cs).intersection(bound)
  if line.is_empty:continue
  q=line.interpolate(.5,normalized=True);k=(name,round(q.x,4),round(q.y,4));out[k]={'name':name,'lng':q.x,'lat':q.y,'sourceTile':str(p.relative_to(R)).replace('\\','/'),'osmId':f.get('id'),'labelRole':'water_name线标注在界内部分的中点，非湖泊质心','wgs84Line':list(line.coords) if line.geom_type=='LineString' else None}
a=json.loads((R/'data/osm-wgs84.json').read_text(encoding='utf-8'));a['lakes']=list(out.values());(R/'data/osm-wgs84.json').write_text(json.dumps(a,ensure_ascii=False,separators=(',',':')),encoding='utf-8');(R/'research/lake-label-decoding.json').write_text(json.dumps({'sourceLayer':'water_name','geometry':'LineString','inProvinceCount':len(out),'entries':list(out.values())},ensure_ascii=False,indent=2),encoding='utf-8');print('lakes',len(out));print(json.dumps([q for q in out.values() if any(x in q['name'] for x in ['居延','呼伦','贝尔','多伦','乌梁素海'])],ensure_ascii=False,indent=2))
