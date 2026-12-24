# -*- coding: utf-8 -*-
"""只读审计浙江独立地理输入；不修改数据，不跨项目回退。"""
import hashlib,json,math
from collections import Counter
from pathlib import Path
from PIL import Image
from shapely.geometry import Polygon
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[3];GEO=ROOT/'data'/'geo';DEM=ROOT/'data'/'dem'
LAYERS=('place','water','waterway','water_name','mountain_peak','park')
BBOX={'lng0':117.8,'lat0':26.8,'lng1':124.0,'lat1':31.8};SEATS=('杭州','宁波','温州','嘉兴','湖州','绍兴','金华','衢州','舟山','台州','丽水')
def transforms():
 def tlat(x,y):
  r=-100+2*x+3*y+.2*y*y+.1*x*y+.2*math.sqrt(abs(x));r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3;r+=(20*math.sin(y*math.pi)+40*math.sin(y/3*math.pi))*2/3;r+=(160*math.sin(y/12*math.pi)+320*math.sin(y*math.pi/30))*2/3;return r
 def tlon(x,y):
  r=300+x+2*y+.1*x*x+.1*x*y+.1*math.sqrt(abs(x));r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3;r+=(20*math.sin(y*math.pi)+40*math.sin(y/3*math.pi))*2/3;r+=(150*math.sin(y/12*math.pi)+300*math.sin(y/30*math.pi))*2/3;return r
 def wgs2gcj(lon,lat):
  a,ee=6378245,.00669342162296594323;dlat,dlon=tlat(lon-105,lat-35),tlon(lon-105,lat-35);rad=lat/180*math.pi;magic=1-ee*math.sin(rad)**2;sq=math.sqrt(magic);dlat=(dlat*180)/((a*(1-ee))/(magic*sq)*math.pi);dlon=(dlon*180)/(a*sq*math.cos(rad)*math.pi);return lon+dlon,lat+dlat
 def cv(lon,lat):
  wl,wa=lon,lat
  for _ in range(4):gl,ga=wgs2gcj(wl,wa);wl+=lon-gl;wa+=lat-ga
  return wl,wa
 return cv
cv=transforms()
def main():
 outline=json.loads((GEO/'zhejiang_outline.json').read_text(encoding='utf-8'));full=json.loads((GEO/'zhejiang_full.json').read_text(encoding='utf-8'));failures=[]
 if len(full.get('features',[]))!=11:failures.append('DataV地市数量不是11')
 if len(outline.get('features',[]))!=1:failures.append('DataV省界不为1个Feature')
 g=outline['features'][0]['geometry'];polys=g['coordinates']if g['type']=='MultiPolygon'else[g['coordinates']];province=unary_union([Polygon([cv(*p)for p in poly[0]],[[cv(*p)for p in ring]for ring in poly[1:]]).buffer(0)for poly in polys]).buffer(0)
 tiles=json.loads((DEM/'tiles.json').read_text(encoding='utf-8'));records=tiles.get('tiles',[]);positions={(x,y)for x in range(tiles['x0'],tiles['x1']+1)for y in range(tiles['y0'],tiles['y1']+1)};seen=set();lo,hi=1e99,-1e99;tilebytes=0
 for t in records:
  key=(t['x'],t['y']);f=DEM/t['file']
  if key in seen or key not in positions:failures.append('DEM清单重复或越界 '+str(key))
  seen.add(key);data=f.read_bytes()
  if len(data)!=t['bytes']or hashlib.sha256(data).hexdigest()!=t['sha256']:failures.append('DEM字节/hash不匹配 '+f.name)
  with Image.open(f)as im:
   if im.size!=(256,256)or im.mode!='RGB':failures.append('DEM尺寸/模式 '+f.name)
   a=im.tobytes();h=[a[i]*256+a[i+1]+a[i+2]/256-32768 for i in range(0,len(a),3)];lo=min(lo,min(h));hi=max(hi,max(h))
  tilebytes+=len(data)
 if seen!=positions:failures.append('DEM块数 '+str(len(seen))+' / '+str(len(positions)))
 if not tiles.get('complete'):failures.append('DEM清单未complete')
 payloads={};types_all={};classes_all={};names={};seats={}
 for layer in LAYERS:
  f=GEO/('osm_'+layer+'.json')
  if not f.exists():failures.append('缺OSM层 '+layer);continue
  p=json.loads(f.read_text(encoding='utf-8'));payloads[layer]=p
  if p.get('bbox')!=BBOX or p.get('zoom')!=10:failures.append('OSM bbox/zoom不匹配 '+layer)
  if p.get('source')!='OpenFreeMap / OpenStreetMap'or not p.get('complete'):failures.append('OSM来源/完整标记缺失 '+layer)
  types=Counter();classes=Counter();cn=Counter()
  for i,feat in enumerate(p.get('features',[])):
   if feat.get('type')not in(1,2,3)or not feat.get('rings'):failures.append(layer+'['+str(i)+']类型/rings无效');continue
   types[feat['type']]+=1;props=feat.get('props',{})
   if not isinstance(props,dict):failures.append(layer+' props无效')
   if props.get('class'):classes[props['class']]+=1
   if props.get('name'):cn[props['name']]+=1
   for ring in feat['rings']:
    for q in ring:
     if not isinstance(q,list)or len(q)!=2 or not(-180<=q[0]<=180 and-90<=q[1]<=90):failures.append(layer+'['+str(i)+']坐标非法');break
  types_all[layer]=dict(types);classes_all[layer]=dict(classes.most_common(30));names[layer]=cn
  print('OSM_LAYER',layer,sum(types.values()),'bytes',f.stat().st_size,'types',dict(types),flush=True)
 for seat in SEATS:
  rows=[]
  for feat in payloads.get('place',{}).get('features',[]):
   if feat['props'].get('name')in(seat,seat+'市'):
    p=feat['rings'][0][0];rows.append({'name':feat['props']['name'],'lng':p[0],'lat':p[1],**feat['props']})
  rows.sort(key=lambda r:(r.get('class')!='city',-(r.get('capital')or 0)))
  if not rows:failures.append('缺11驻地OSM点 '+seat)
  else:
   r=rows[0];inside=province.covers(__import__('shapely').geometry.Point(r['lng'],r['lat']));seats[seat]={**r,'insideWgsProvince':inside}
   if not inside:failures.append('驻地不在转换后省界 '+seat)
 print('PREF_SEATS',json.dumps(seats,ensure_ascii=False),flush=True)
 groups={'钱塘江':('钱塘江','钱塘','Qiantang'),'富春江':('富春江','富春'),'曹娥江':('曹娥江','曹娥'),'瓯江':('瓯江',),'椒江':('椒江','灵江'),'甬江':('甬江','奉化江','余姚江'),'太湖':('太湖','太浦河','太浦'),'海岸':('杭州湾','象山湾','三门湾','台州湾','乐清湾','温州湾','东海')};coverage={}
 for group,terms in groups.items():
  rows={src:{nm:c[nm]for nm in sorted(set(terms)&set(c))}for src,c in [('waterway',names.get('waterway',Counter())),('water_name',names.get('water_name',Counter())),('water_polygon',names.get('water',Counter()))]};coverage[group]=rows
  if not any(rows.values()):failures.append('水系关键词完全缺失 '+group)
 print('REQUIRED_NAMES',json.dumps(coverage,ensure_ascii=False),flush=True)
 result={'complete':not failures,'boundaryCityCount':len(full['features']),'dem':{'bbox':tiles['bbox'],'zoom':tiles['zoom'],'x0':tiles['x0'],'x1':tiles['x1'],'y0':tiles['y0'],'y1':tiles['y1'],'expected':len(positions),'actual':len(records),'bytes':tilebytes,'minElevation':lo if records else None,'maxElevation':hi if records else None},'osm':{'bbox':BBOX,'zoom':10,'featureCounts':{l:len(payloads.get(l,{}).get('features',[]))for l in LAYERS},'geometryTypes':types_all,'classCounts':classes_all,'hydrology':coverage},'prefectureSeats':seats,'failures':sorted(set(failures))};print('AUDIT_JSON',json.dumps(result,ensure_ascii=False),flush=True)
 return 0 if not failures else 1
raise SystemExit(main())
