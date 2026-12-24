import json,math,os
from pathlib import Path
from pyrosm import OSM
root=Path(__file__).resolve().parents[1];src=root/'data/osm/china-latest.osm.pbf'
expected=1674241325
if not src.is_file() or src.stat().st_size!=expected:raise SystemExit(f'incomplete PBF actual={src.stat().st_size if src.exists() else None} expected={expected}')
print('REAL PBF SIZE',src.stat().st_size,flush=True)
osm=OSM(str(src),bounding_box=[113.3,35.9,120.1,42.8])
query='承德避暑山庄|金山岭长城|老龙头|鸽子窝|白洋淀|西柏坡纪念馆|隆兴寺|赵州桥|清东陵|清西陵|百里峡|白石山|嶂石岩|苍岩山|桥楼殿|广府古城|娲皇宫|响堂山|崆山白云洞|沧州铁狮子|太舞|崇礼'
pattern=query
def filt(f):f["name"]=f["name"].fillna('');return f.name().str.contains(pattern,regex=True)
def geo(g):
 p=g.representative_point() if g is not None else None
 return [round(p.x,7),round(p.y,7)] if p is not None and not p.is_empty else None
def export(name,f):
 f=f.copy();f['valid_name']=f['name'].fillna('')+' '+f['name:zh'].fillna('') if 'name:zh' in f else f['name'].fillna('')
 if valid_names not in globals():valid_names=[]
 valid_names.append(f[f.valid_name.str.contains(pattern,regex=True)][['obj_type','valid_name']].to_dict(orient='records'))
 print(name,len(f),flush=True)
valid_names=[]
for key,kwargs in [('namedareas',{'get_area':True,'filter_osm_keys':['historic','tourism','leisure','aeroway']}),('natural',{'get_area':True,'filter_osm_keys':['natural','water']}),('waterways',{'filter_osm_keys':['waterway']}),('places',{'filter_osm_keys':['place']}),('pois',{'filter_osm_keys':['tourism','historic','amenity']})]:
 try:
  f=osm.get_named(**kwargs) if key!='waterways' else osm.get_network(network_type='waterway')
 except KeyError:continue
 ID='valid_name'
 if f is None:continue
 f[ID]=f['name'].fillna('')+' '+f['name:zh'].fillna('') if 'name:zh' in f else f['name'].fillna('')
 m=f[ID].str.contains(pattern,regex=True)
 if not m.any():continue
 cols=['obj_type',ID,'geometry']+[c for c in ['name','name:zh','name:en','historic','tourism','leisure','natural','water','waterway','place','ele','capital','wikidata','wikipedia'] if c in f]
 rows=[]
 for _,r in f.loc[m,cols].iterrows():
  rows.append({k:(v if v is None or not isinstance(v,object) or not hasattr(v,'__geo_interface__') else v) for k,v in r.to_dict().items() if k!='geometry'}|{'geometry':r.geometry.__geo_interface__,'type':1 if r.geometry.geom_type=='Point' else 2 if 'Line' in r.geometry.geom_type else 3,'centroid':geo(r.geometry)})
 (root/'data/geo'/('osm_'+key+'_site_matches.json')).write_text(json.dumps({'source':'Geofabrik china-latest.osm.pbf direct bbox 113.3,35.9,120.1,42.8, ODbL','features':rows},ensure_ascii=False,indent=2),'utf8');print(key,'matched',len(rows),flush=True)
try:
 f=osm.get_network(network_type='waterway');records=[]
 for _,r in f.iterrows():
  nm=r.get('name');ln=r.get('length')
  if nm and ln and ln>=2500 and r.geometry and r.geometry.length>.025:
   records.append({'type':2,'props':{'name':nm,'class':r.get('waterway')},'rings':[[list(q[:2]) for q in r._geometry.coords]],'geometry':r.geometry.__geo_interface__})
 (root/'data/geo/osm_map_waterway.json').write_text(json.dumps({'source':'Geofabrik actual subset','features':records},ensure_ascii=False,indent=1),'utf8');print('WATERWAY',len(records),flush=True)
except Exception as e:print('WATERWAYERR',repr(e),flush=True)
try:
 f=osm.get_data_by_custom_criteria(custom_filter={'natural':['water','bay','strait']})
 records=[]
 for _,r in f.iterrows():
  g=r.geometry
  if not g or g.geom_type not in ('Polygon','MultiPolygon') or g.area<.0007:continue
  nm=r.get('natural');cl=r.get('water');props={'name':r.get('name'),'class':'river' if cl=='river' else 'lake'}
  for geom in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
   records.append({'type':3,'props':props,'rings':[[list(q[:2]) for q in geom.exterior.coords]]+[[[list(q[:2]) for q in ring.coords] for ring in geom.interiors]][0]})
 (root/'data/geo/osm_map_water.json').write_text(json.dumps({'source':'Geofabrik actual subset','features':records},ensure_ascii=False,indent=1),'utf8');print('WATERPOLYS',len(records),flush=True)
except Exception as e:print('WATERERR',repr(e),flush=True)
for field,filename in [('place','osm_map_place.json'),('natural','osm_map_mountain_peak.json'),('name','osm_map_water_name.json')]:
 try:
  if filename=='osm_map_place.json':f=osm.get_data_by_custom_criteria(custom_filter={'place':['city','town','village']})
  elif filename=='osm_map_mountain_peak.json':f=osm.get_data_by_custom_criteria(custom_filter={'natural':['peak']})
  else:continue
  rows=[]
  for _,r in f.iterrows():
   if r.geometry.geom_type!='Point' or not r.get('name'):continue
   props={'name':r.get('name'),'class':r.get('place'),'capital':r.get('capital'),'ele':r.get('ele'),'name:zh':r.get('name:zh')}
   rows.append({'type':1,'props':props,'rings':[[r.geometry.x,r.geometry.y]]})
  (root/'data/geo'/filename).write_text(json.dumps({'source':'Geofabrik actual subset','features':rows},ensure_ascii=False,indent=1),'utf8');print(field,len(rows),flush=True)
 except Exception as e:print(field,repr(e),flush=True)
print('CROP_DONE',flush=True)
