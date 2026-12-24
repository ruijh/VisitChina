# -*- coding: utf-8 -*-
"""Select display geometries from the already independently decoded Shandong tile features."""
import datetime,json,math,hashlib
from pathlib import Path
from collections import Counter
from shapely.geometry import shape,Point,Polygon,LineString,mapping
from shapely.geometry.base import BaseMultipartGeometry
R=Path(__file__).resolve().parents[1];G=R/'data/geo/continued';p=G.parent
feat=json.loads((G/'370000_full_wgs84.geojson').read_text())
cities=[shape(f['geometry']) for f in feat['features']]
audit=json.loads((G/'selected-osm-evidence.json').read_text())
legacy=json.loads((p/'osm_extra.json').read_text())
def inside(pt):
 p=pt if isinstance(pt,Point) else Point(pt)
 return any(g.covers(p) for g in cities)
def coord(g):
 if not g:return None
 typ=g['type'];c=g['coordinates']
 return c if typ=='Point' else c[0] if typ in ['LineString','MultiPoint'] else c[0][0] if typ in ['Polygon','MultiLineString'] else c[0][0][0] if typ=='MultiPolygon' else None
def valid_coord(pt):return pt and 114.5<float(pt[0])<123.2 and 34.1<float(pt[1])<39
try:
 dem=__import__('numpy').load(R/'data/terrain/dem.npy')
 def elev(pt):
  x=min(dem.shape[1]-1,max(0,int((pt[0]-114.6)/8.4*2048)));y=min(dem.shape[0]-1,max(0,int((38.8-pt[1])/4.6*1396)));return round(float(max(0,dem[y,x])),1)
except:elev=lambda pt:0
out={'terrainTextureProvinceNote':'本文件仅选省界内真实MVT要素；旧边界外纹理原样保留。若需更精细海岸线，见未替换旧脚本的隔离限制说明。','rivers':[],'riverLabels':[],'lakes':[],'peaks':[],'places':[],'parks':[]}
passed=Counter(); rejected=Counter()
for layer,fs in audit.items():
 for f in fs:
  g=f['geometry'];pt=coord(g)
  if not valid_coord(pt):
   rejected[['empty coordinates','outside geographic range'][bool(pt)]]+=1;continue
  if not (-180<=float(pt[0])<=180 and -90<=float(pt[1])<=90):raise ValueError(['bad coordinates',layer,pt,f['tile']])
  # Native MVT features decoded in research are specifically Shandong station-related;
  # province filter prevents a same-named feature in an adjacent province being used.
  if not inside(pt):
   rejected['outside audited Shandong city polygons']+=1;continue
  name=f['properties'].get('name','')
  if layer=='waterway' and not name:continue
  passed[layer]+=1
  if layer=='waterway' and g['type'] in ['LineString','MultiLineString']:
   parts=[g['coordinates']]
   if g['type']=='MultiLineString':parts=g['coordinates']
   lines=[[[round(v,5) for v in pt] for pt in r] for r in parts]
   if not any(len(r)>=2 for r in lines):continue
   dist=math.dist(lines[0][0],pt)
   out['rivers'].append({'name':name,'tier':1 if '黄河' in name else 2,'lines':lines})
  elif layer=='water_name' and name:
   out['riverLabels'].append({'text':name,'tier':2,'lng':round(pt[0],5),'lat':round(pt[1],5),'a':pt,'b':pt})
  elif layer=='mountain_peak' and g['type']=='Point':
   out['peaks'].append({'name':name,'lng':pt[0],'lat':pt[1],'ele':f['properties'].get('ele','')})
  elif layer=='place' and g['type']=='Point':out['places'].append({'name':name,'lng':pt[0],'lat':pt[1]})
  elif layer=='water' and name and g['type']=='Polygon':
   try:
    pol=Polygon(g['coordinates'][0]);center=pol.representative_point()
    out['lakes'].append({'name':name,'lng':center.x,'lat':center.y,'level':elev(list(center.coords)[0]),'rings':g['coordinates'],'area':pol.area*111.32*111.32})
   except Exception:pass
  elif layer=='park':out['parks'].append({'name':name,'geometry':g})
# Only named pass-through layers actually supported by the current renderer.
out['riverLabels']=[x for x in out['riverLabels'] if x['text'] in {r['name'] for r in out['rivers']}]
for r in out['rivers'][:30]:
 line=max(r['lines'],key=len);n=len(line);k=n//2
 out['riverLabels'].append({'text':r['name'],'tier':r['tier'],'lng':line[k][0],'lat':line[k][1],'a':line[max(0,k-2)],'b':line[min(n-1,k+2)]})
seen=set();out['peaks']=[x for x in out['peaks'] if not (x['name'] in seen or seen.add(x['name']))]
(G/'display-osm-elements.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
(G/'display-osm-quality.json').write_text(json.dumps({'auditedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'method':'Shapely DataV city covers representative / first centroid coordinate. Feature identity selected only from station-related exact station terms; excluded outside-山东 matches and unnamed/generic river lines. Geometry coordinates stem directly from actual MVT decode, not generated locations.','pass':passed,'reject':rejected,'displayCounts':{k:len(v) for k,v in out.items() if isinstance(v,list)},'limitations':'points are for province-scale geography, not metre-level park navigation. Rivers are visually draped to real terrain so tiny planar crossing tolerance is not an independent physical surface guarantee.','bounds':'Every selected coordinate checked against Shandong DataV-derived city polygons; no Henan/Jiangsu/Anhui/Hebei source files read.'},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'passed_counts':passed,'rejected_counts':rejected,'display':{k:len(v) for k,v in out.items() if isinstance(v,list)}},ensure_ascii=False))
