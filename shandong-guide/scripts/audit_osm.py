# -*- coding: utf-8 -*-
"""Derive per-stop WGS84 evidence only from local Shandong OpenFreeMap MVT."""
import datetime,hashlib,json,math
from pathlib import Path
from collections import Counter
import mapbox_vector_tile as mvt
from shapely.geometry import shape,Point,LineString,Polygon,MultiPolygon
ROOT=Path(__file__).resolve().parents[1]; GEO=ROOT/'data/geo'; (GEO/'continued').mkdir(parents=True,exist_ok=True); SEL=json.loads((ROOT/'research/selection-and-licence-policy.json').read_text(encoding='utf-8'))['selected']
allstops=[json.loads((ROOT/f'research/attractions_{p}.json').read_text(encoding='utf-8')) for p in ['a','b']];stops={x['id']:x for a in allstops for x in a}
terms={'taishan':['泰山','玉皇顶'],'qufu':['孔庙','大成殿'],'penglai':['蓬莱阁'],'laoshan':['崂山','巨峰'],'baotu':['趵突泉'],'zhanqiao':['栈桥','回澜阁'],'badaguan':['八大关','花石楼'],'beer':['青岛啤酒博物馆'],'liugongdao':['刘公岛','甲午战争'],'taierzhuang':['台儿庄'],'qingzhou':['青州古城'],'zhoucun':['周村'],'weifang':['风筝博物馆'],'guangyue':['光岳楼'],'wanpingkou':['万平口'],'weishanhu':['微山湖','微山岛'],'qianfoshan':['千佛山'],'xinhaoshan':['信号山'],'chengshantou':['成山头'],'yangjiabu':['杨家埠']}
counts=Counter();props={};propSets={};layers={};tileRecords=[]
for p in sorted((GEO/'ofm/10').glob('*/*.pbf')):
 x=int(p.parent.name);y=int(p.stem);data=mvt.decode(p.read_bytes());counts['tiles']+=1
 tileRecords.append({'tile':str(p.relative_to(ROOT)),'z':10,'x':x,'y':y,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'layers':{k:len(v['features']) for k,v in data.items()}})
 for layer,obj in data.items():
  if layer not in ['place','water','waterway','water_name','mountain_peak','park']:continue
  counts[layer]+=len(obj['features']);extent=obj['extent'];props[layer]=sorted(propSets.get(layer,set())|{k for f in obj['features'] for k in f.get('properties',{})})
  def conv(v):
   xx=v[0]/extent+x; yy=v[1]/extent+y
   return [xx/1024*360-180,math.degrees(math.atan(math.sinh(math.pi*(1-2*yy/1024))))]
  def geom(g):
   if isinstance(g,list):
    if len(g)>=2 and isinstance(g[0],(int,float)):return conv(g)
    return [geom(q) for q in g]
   return g
  for f in obj['features']:
   n=f.get('properties',{}).get('name','');
   if not any(any(term in n for term in terms[s]) for s in SEL):continue
   g={'type':f['geometry']['type'],'coordinates':geom(f['geometry']['coordinates'])}; layers.setdefault(layer,[]).append({'geometry':g,'properties':f['properties'],'tile':f'10/{x}/{y}','type':f['type']})
(GEO/'continued/osm-layer-audit.json').write_text(json.dumps({'auditedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':(GEO/'ofm/tiles.json').read_text(encoding='utf-8'),'decode':'mapbox_vector_tile decoded actual z10 files; extent per layer; global tile XY = x+localX/extent, y+localY/extent; lon=globalX/2**10*360-180, lat=atan(sinh(pi*(1-2*globalY/2**10))); input 4096, decoded objects non-empty','tiles':tileRecords,'layerFeatureCount':dict(counts),'propertyKeys':props},ensure_ascii=False,indent=2),encoding='utf-8')
(GEO/'continued/selected-osm-evidence.json').write_text(json.dumps(layers,ensure_ascii=False,indent=2),encoding='utf-8')
# Preserve neutral representative points, do not manufacture exact building coordinates.
rows=[]
for aid in SEL:
 s=stops[aid];point=Point(s['lon'],s['lat']); kinds={'taishan':('summit','泰山玉皇顶山岳代表点；示意山地位置','山东OpenFreeMap place/mountain_peak与既有坐标对照','山地大范围，点位不代表登山入口'),'qufu':('specific_building','曲阜三孔范围内孔庙代表点','既有资料、Commons孔庙GPS及山东OSM公园对照','孔庙核心范围代表点，不是孔府或孔林入口'),'laoshan':('large_area','崂山山体位置示意','山东OpenFreeMap place、既有资料','景区大范围；不对应单独售票线、宫殿或索道站'),'baotu':('spring_attraction','趵突泉核心泉池代表点','山东OpenFreeMap公园与既有资料','核心泉池而非景区售票门'),'liugongdao':('large_area','刘公岛岛屿代表点','既有资料及山东OSM公园对照','岛屿/旅游区大范围，不代表轮渡码头或纪念馆'),'taierzhuang':('large_area','台儿庄古城代表点','既有资料及山东OSM公园对照','核心古城范围，非东门或大战纪念馆'),'qingzhou':('large_area','青州古城代表点','Commons GPS及既有资料','古城代表点，非阜财门入口或青州博物馆'),'zhoucun':('large_area','周村古商城古街代表点','既有资料及山东OSM公园对照','街区代表点，非入口/大染坊'),'wanpingkou':('large_area','万平口海洋公园海岸代表点','既有资料及山东OSM公园对照','海岸景区代表点，非潮汐塔或1号门'),'weishanhu':('large_area','微山湖湖域代表点','既有资料、Commons微山湖GPS及山东OSM水域','湖域景观点位，非码头或铁道游击队纪念园'),'qianfoshan':('large_area','千佛山公园代表点','Commons GPS、既有资料及OpenFreeMap名称','山体公园代表点，非北门、兴国禅寺或千佛崖'),'chengshantou':('large_area','成山头风景区海岸代表点','既有资料及山东OSM公园对照','景区海岸范围，非灯塔或始皇庙入口')}
 if aid in kinds:kind,purpose,source,scope=kinds[aid]
 else:
  source='山东OpenFreeMap数据及既有坐标对照；Commons图像源页'
  kind='specific_building';scope='具体建筑/文化场所代表点，不宣称馆门或售票口位置'
  if aid in ['zhanqiao','badaguan']:kind='heritage_structure';scope='栈桥回澜阁或八大关花石楼附近代表点；不把城市经纬误当建筑精确坐标'
  if aid=='chengshantou':kind='large_area'
  purpose=s['name']+'位置示意'
 rows.append({'id':aid,'name':s['name'],'lon':s['lon'],'lat':s['lat'],'crs':'WGS84 EPSG:4326 (often written lon,lat)','pointType':kind,'purpose':purpose,'scope':scope,'source':source,'sources':s['sources'],'navigation':'仅用于省域地图展示，非米级导航；实际集合点、入口、交通与开放请以官方信息为准','sourcePhotoCoordinates':'see research/commons-current.json; raw WGS84 if available; no geolocation inference from visual','relatedOsm':[{'layer':k,'name':v['properties'].get('name'),'tile':v['tile']} for k,vs in layers.items() for v in vs if any(t in (v['properties'].get('name') or '') for t in terms[aid])][:20]})
(ROOT/'research/station-representative-points.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'counts':counts,'properties':props,'relatedLayerCounts':{k:len(v) for k,v in layers.items()},'stations':rows},ensure_ascii=False))
