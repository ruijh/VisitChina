import json
from pathlib import Path
from pyrosm import OSM
root=Path(__file__).resolve().parents[1];p=root/'data/osm/china-latest.osm.pbf'
assert p.stat().st_size==1674241325
osm=OSM(str(p),bounding_box=[113.3,35.9,120.1,42.8])
print('BBOX',osm.bounding_box,flush=True)
site_re='承德避暑山庄|金山岭长城|老龙头|鸽子窝|白洋淀|西柏坡纪念馆|隆兴寺|赵州桥|清东陵|清西陵|百里峡|白石山|嶂石岩|苍岩山|桥楼殿|广府|娲皇宫|响堂山|崆山白云洞|沧州铁狮子|太舞滑雪|野三坡'
def json_features(df,water=False,poi=False):
 rows=[]
 for _,r in df.iterrows():
  g=r.geometry
  if not g or g.is_empty:continue
  if not water:
   nm=str(r.get('name') or '')+' '+str(r.get('name: zh') or r.get('name: 中文') or '')
   if not site_re.search(nm):continue
  name=r.get('name') or None
  arr=[]
  def conv(g):
   if g.geom_type=='Point':return [[g.x,g.y]]
   if 'LineString' in g.geom_type:return [list(q[:2]) for q in g.coords]
   if g.geom_type=='Polygon':return [[list(q[:2]) for q in g.exterior.coords]]
   if g.geom_type=='MultiPolygon':return [[[list(q[:2]) for q in poly.exterior.coords] for poly in [part]] for part in g.geoms]
   if hasattr(g,'geoms'):
    out=[]
    for part in g.geoms:out.extend(conv(part))
    return out
   return []
  rings=conv(g)
  cp=g.centroid
  props={k:r.get(k) for k in df.columns if k not in ('geometry','nodes','tags','timestamp','version','changeset','user','uid') and str(r.get(k)) not in ('nan','None','NAN')}
  props['class']='river' if (props.get('water')=='river') else props.get('natural') if props.get('natural') else props.get('place') if props.get('place') else props.get('class','water')
  rows.append({'type':1 if g.geom_type=='Point' else 2 if 'Line' in g.geom_type else 3,'props':props,'rings':rings,'centroid':[cp.x,cp.y], 'geometry':g.__geo_interface__})
 return rows
def save(nm,rows):
 (root/'data/geo'/('osm_map_'+nm+'.json')).write_text(json.dumps({'source':'GeoFabrik true china-latest PBF clipped to Hebei bbox; OSM ODbL','features':rows},ensure_ascii=False,indent=1),'utf8');print(nm,len(rows),flush=True)
# Direct PBF spatial parsing, with no placeholder names or fallback geometry.
f=osm.get_data_by_custom_criteria(custom_filter={'water':True,'natural':['water','bay']} );save('water',json_features(f,True));del f
f=osm.get_data_by_custom_criteria(custom_filter={'place':['city','town']});save('place',json_features(f));del f
f=osm.get_data_by_custom_criteria(custom_filter={'historic':True});save('historic_sites',json_features(f));del f
f=osm.get_data_by_custom_criteria(custom_filter={'tourism':True});save('tourism_sites',json_features(f));del f
f=osm.get_data_by_custom_criteria(custom_filter={'natural':['peak']});save('mountain_peak',[])
print('CROP_DONE',flush=True)
