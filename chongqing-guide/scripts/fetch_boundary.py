import json,math,hashlib,urllib.request
from pathlib import Path
from shapely.geometry import shape, mapping, Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely.validation import make_valid
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data/boundary/raw'; RAW.mkdir(parents=True,exist_ok=True)
OUT=ROOT/'data/boundary'; GEO=ROOT/'data/geo'; GEO.mkdir(exist_ok=True)
SRC={'province':'https://geo.datav.aliyun.com/areas_v3/bound/500000.json','full':'https://geo.datav.aliyun.com/areas_v3/bound/500000_full.json'}
def get(name,url):
  p=RAW/f'datav_{name}_gcj02.json'
  if p.exists(): return p.read_bytes()
  req=urllib.request.Request(url,headers={'User-Agent':'ChongqingTravelMap/1.0'})
  with urllib.request.urlopen(req,timeout=90) as r: raw=r.read()
  p.write_bytes(raw); return raw
a_=6378245.0; ee=0.00669342162296594323
def tlat(x,y):
  r=-100+2*x+3*y+0.2*y*y+0.1*x*y+0.2*math.sqrt(abs(x)); r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3
  r+=(20*math.sin(y*math.pi)+40*math.sin(y/3*math.pi))*2/3; r+=(160*math.sin(y/12*math.pi)+320*math.sin(y*math.pi/30))*2/3; return r
def tlng(x,y):
  r=300+x+2*y+0.1*x*x+0.1*x*y+0.1*math.sqrt(abs(x)); r+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3
  r+=(20*math.sin(x*math.pi)+40*math.sin(x/3*math.pi))*2/3; r+=(150*math.sin(x/12*math.pi)+300*math.sin(x/30*math.pi))*2/3; return r
def g2w(lng,lat):
  dlat=tlat(lng-105,lat-35); dlng=tlng(lng-105,lat-35); rad=lat/180*math.pi; mg=math.sin(rad); mg=1-ee*mg*mg; sq=math.sqrt(mg)
  dlat=dlat*180/((a_*(1-ee))/(mg*sq)*math.pi); dlng=dlng*180/(a_*math.cos(rad)/sq*math.pi)
  wlng=lng-dlng; wlat=lat-dlat
  for _ in range(12):
    dd=tlat(wlng-105,wlat-35); de=tlng(wlng-105,wlat-35); rr=wlat/180*math.pi; mm=math.sin(rr); mm=1-ee*mm*mm; ss=math.sqrt(mm)
    dd=dd*180/((a_*(1-ee))/(mm*ss)*math.pi); de=de*180/(a_*math.cos(rr)/ss*math.pi)
    wlng=(lng-de); wlat=(lat-dd)
  return wlng,wlat
def conv(c,depth=0):
  if isinstance(c[0],(int,float)): return list(g2w(c[0],c[1]))
  return [conv(x,depth+1) for x in c]
def rings_of(g):
  if g.geom_type=='Polygon': return ([list(g.exterior.coords)]+[list(r.coords) for r in g.interiors])
  out=[]
  for p in g.geoms: out+=rings_of(p)
  return out
def clean(g):
  if not g.is_valid: g=make_valid(g)
  polys=[]
  for p in (g.geoms if g.geom_type in ('MultiPolygon','GeometryCollection') else [g]):
    if p.geom_type!='Polygon' or p.is_empty: continue
    ext=list(p.exterior.coords); holes=[list(r.coords) for r in p.interiors]
    if len(ext)<4: continue
    q=Polygon(ext,holes)
    if not q.is_valid: q=make_valid(q); return clean(q)
    if q.area<=0: continue
    polys.append(q)
  return MultiPolygon(polys) if len(polys)>1 else polys[0]
def audit_geom(g):
  rs=rings_of(g); return {'type':g.geom_type,'valid':bool(g.is_valid),'area_deg2':round(g.area,8),'polygons':len(g.geoms) if g.geom_type=='MultiPolygon' else 1,'rings':len(rs),'holes':sum(1 for p in (g.geoms if g.geom_type=='MultiPolygon' else [g]) for _ in p.interiors),'min_ring_pts':min(len(r) for r in rs),'all_rings_ge4':all(len(r)>=4 for r in rs),'bounds':[round(x,6) for x in g.bounds]}
audit={'source':SRC,'raw':{},'province':None,'districts':None,'checks':{}}
for k,u in SRC.items():
  raw=get(k,u); audit['raw'][k]={'url':u,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def build(name):
  raw=(RAW/f'datav_{name}_gcj02.json').read_bytes(); j=json.loads(raw.decode('utf-8'))
  feats=[]
  for f in j['features']:
    g=shape(f['geometry']); cg=conv(f['geometry']['coordinates']); gg=clean(shape({'type':f['geometry']['type'],'coordinates':cg}))
    props={k:v for k,v in (f.get('properties') or {}).items() if k in ('adcode','name','center','centroid','level','childrenNum')}
    feats.append({'type':'Feature','properties':props,'geometry':mapping(gg)})
  return feats
pf=build('province'); prov=clean(unary_union([shape(f['geometry']) for f in pf]))
(OUT/'chongqing_province_wgs84.geojson').write_text(json.dumps({'type':'FeatureCollection','name':'chongqing_province_wgs84','source':'DataV 500000 (GCJ-02) -> WGS-84 iterative inverse','features':[{'type':'Feature','properties':{'name':'重庆市','adcode':'500000'},'geometry':mapping(prov)}]},ensure_ascii=False,separators=(',',':')),'utf-8')
df=build('full'); dists=[]
for f in df:
  if 'geometry' not in f or not f['geometry']: continue
  gg=clean(shape(f['geometry'])); dists.append({'type':'Feature','properties':f['properties'],'geometry':mapping(gg)})
du=clean(unary_union([shape(f['geometry']) for f in dists]))
(OUT/'chongqing_districts_wgs84.geojson').write_text(json.dumps({'type':'FeatureCollection','name':'chongqing_districts_wgs84','source':'DataV 500000_full (GCJ-02) -> WGS-84 iterative inverse','features':dists},ensure_ascii=False,separators=(',',':')),'utf-8')
inter=prov.intersection(du).area; sd=prov.symmetric_difference(du).area
audit['province']=audit_geom(prov); audit['districts']={'count':len(dists),'names':[f['properties'].get('name') for f in dists],'union':audit_geom(du)}
audit['checks']={'province_valid':bool(prov.is_valid) and prov.area>0,'all_districts_valid_area':all(clean(shape(f['geometry'])).is_valid and clean(shape(f['geometry'])).area>0 for f in dists),'district_count':len(dists),'province_area_deg2':round(prov.area,8),'districts_union_area_deg2':round(du.area,8),'intersection_area_deg2':round(inter,8),'symmetric_diff_area_deg2':round(sd,8),'union_coverage_ratio':round(inter/prov.area,6),'symmetric_diff_ratio':round(sd/prov.area,8),'province_bounds_wgs84':[round(x,6) for x in prov.bounds],'all_rings_ge4':audit_geom(prov)['all_rings_ge4'] and audit['districts']['union']['all_rings_ge4']}
(OUT/'boundary-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=1),'utf-8')
def rnd(g):
  rs=rings_of(g); return [[[round(x,6),round(y,6)] for x,y in r] for r in rs]
bd={'source':'DataV 500000 / 500000_full; WGS-84','province':rnd(prov),'districts':[{'name':f['properties'].get('name'),'adcode':f['properties'].get('adcode'),'center':[round(v,6) for v in g2w(*f['properties']['center'])] if f['properties'].get('center') else None,'rings':rnd(clean(shape(f['geometry'])))} for f in dists]}
(GEO/'boundary.json').write_text(json.dumps(bd,ensure_ascii=False,separators=(',',':')),'utf-8')
print(json.dumps(audit['checks'],ensure_ascii=False,indent=1))
print('province bounds raw-vs-wgs sample:',pf[0]['properties'].get('name'), list(shape(pf[0]['geometry']).bounds))
print('DONE')