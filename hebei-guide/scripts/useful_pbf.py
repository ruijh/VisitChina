import json
from pathlib import Path
from pyrosm import OSM
root=Path(__file__).resolve().parents[1];osm=OSM(str(root/'data/osm/china-latest.osm.pbf'), bounding_box=[113.3,35.9,120.1,42.8])
def site(r):
 s=str(r.get('name') or '')+' '+str(r.get('name:zh') or '')
 return any(x in s for x in ['承德避暑山庄','金山岭长城','老龙头','鸽子窝','白洋淀','西柏坡纪念馆','隆兴寺','赵州桥','清东陵','清西陵','百里峡','白石山','嶂石岩','苍岩山','桥楼殿','广府古城','娲皇宫','响堂山','崆山白云洞','沧州铁狮子','太舞滑雪','野三坡'])
def out(name,cf):
 f=osm.get_data_by_custom_criteria(custom_filter=cf);res=[]
 for _,r in f.iterrows():
  if not site(r) or r.geometry is None or r.geometry.is_empty:continue
  g=r.geometry;res.append({'type':1 if g.geom_type=='Point' else 2 if 'Line' in g.geom_type else 3,'name':r.get('name'),'obj_type':r.get('obj_type'),'tags':{k:r.get(k) for k in ['name:zh','name:en','historic','tourism','leisure','water','natural','wikidata','wikipedia','ele'] if r.get(k) is not None and str(r.get(k))!='nan'},'geometry':g.__geo_interface__,'centroid':[g.centroid.x,g.centroid.y]})
 (root/'data/geo'/('osm_'+name+'_site_matches.json')).write_text(json.dumps({'source':'GeoFabrik download direct cropped to Hebei bbox; actual OSM objects','features':res},ensure_ascii=False,indent=2),'utf8');print(name,len(res),flush=True)
for name,cf in [('historic',{'historic':True}),('tourism',{'tourism':True}),('leisure',{'leisure':True}),('natural',{'natural':True}),('amenity',{'amenity':True})]:out(name,cf)
for name,cf in [('places',{'place':['city','town']}),('peaks',{'natural':['peak']})]:
 f=osm.get_data_by_custom_criteria(custom_filter=cf);res=[]
 for _,r in f.iterrows():
  if r.geometry is None or r.geometry.geom_type!='Point' or not r.get('name'):continue
  g=r.geometry;res.append({'type':1,'props':{'name':r.get('name'),'class':r.get('place'),'capital':r.get('capital'),'ele':r.get('ele'),'name:zh':r.get('name:zh')},'rings':[[g.x,g.y]]})
 nm='place' if name=='places' else 'mountain_peak';(root/'data/geo'/('osm_map_'+nm+'.json')).write_text(json.dumps({'source':'GeoFabrik direct subset','features':res},ensure_ascii=False,indent=1),'utf8');print('direct',nm,len(res),flush=True)
# River lines: named stretches >=3 degrees-free (~2km+) are strictly geometry, not created by hand.
f=osm.get_network(network_type='waterway');res=[]
for _,r in f.iterrows():
 nm=r.get('name');g=r.geometry
 if not nm or g is None or g.geom_type!='LineString' or r.get('length',0)<2200:continue
 coords=[list(v[:2]) for v in g.coords]
 res.append({'type':2,'props':{'name':nm,'class':r.get('waterway')},'rings':coords})
(root/'data/geo/osm_map_waterway.json').write_text(json.dumps({'source':'GeoFabrik actual PBF, Hebei bbox','features':res},ensure_ascii=False,indent=1),'utf8');print('waterway',len(res),flush=True)
