# -*- coding: utf-8 -*-
import hashlib,json,math,os,re
from pathlib import Path
from PIL import Image
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
ROOT = Path(__file__).resolve().parents[1]
PROVINCE = ROOT.name.removesuffix('-guide')
assert PROVINCE in ('sichuan','gansu')
BOUNDS = {'sichuan':(97.25,108.85,25.75,34.6),'gansu':(92.0,109.45,32.2,43.65)}[PROVINCE]
def load(rel):
 with (ROOT/rel).open(encoding='utf-8-sig') as f:return json.load(f)
def rows(data):
 if isinstance(data,list):return data
 return data.get('items') or data.get('coords') or []
master=load('data/attractions.json');sites=master['attractions'];ids=[x['id'] for x in sites]
report={'province':PROVINCE,'expectedStations':20,'checks':{},'issues':[]}
def check(name,condition,detail):
 report['checks'][name]={'pass':bool(condition),'detail':detail}
 if not condition:report['issues'].append(name+': '+str(detail))
check('uniqueTwenty',len(ids)==len(set(ids))==20 and set(ids)==set(master['order']),ids)
coordRows=rows(load('research/coords.json'));coords={x.get('id'):x for x in coordRows}
check('allCoordsSourced',all(s['id'] in coords and isinstance(coords[s['id']].get('coordSource'),str) and coords[s['id']]['coordSource'].startswith('http') for s in sites),len(coords))
check('allCoordsInWorkingBounds',all(BOUNDS[0]<=coords.get(s['id'],{}).get('lng',0)<=BOUNDS[1] and BOUNDS[2]<=coords.get(s['id'],{}).get('lat',0)<=BOUNDS[3] for s in sites),'WGS84 working bbox')
selected=rows(load('photos/selected.json'));photos={x.get('id'):x for x in selected}
photosReport=[]
for s in sites:
 ph=photos.get(s['id'],{});file=ph.get('file') or ph.get('filename');p=ROOT/'photos'/'final'/file if isinstance(file,str) and Path(file).name==file else None
 detail={'id':s['id'],'file':file,'source':ph.get('page'),'artist':ph.get('artist'),'license':ph.get('license')}
 if p and p.is_file():
  digest=hashlib.sha256(p.read_bytes()).hexdigest();detail['sha256']=digest;detail['bytes']=p.stat().st_size
  try:
   with Image.open(p) as im:im.load();detail['size']=im.size;detail['validImage']=min(im.size)>=400 and im.format in ('JPEG','PNG')
  except Exception:detail['validImage']=False
 else:detail['validImage']=False
 detail['metadataComplete']=bool(ph.get('page','').startswith('http') and ph.get('artist') and ph.get('license') and ph.get('checked'))
 photosReport.append(detail)
check('photoFilesMetadata',all(x.get('validImage') and x.get('metadataComplete') for x in photosReport),len(photosReport))
layerNames=['place','water','waterway','water_name','mountain_peak','park'];layers={}
for layer in layerNames:
 data=load('data/geo/osm_'+layer+'.json');layers[layer]=len(data.get('features',[]))
check('osmLayersPresent',all(layers.values()),layers)
waterNames={f.get('props',{}).get('name') for layer in ('waterway','water_name') for f in load('data/geo/osm_'+layer+'.json')['features']}
wanted={'sichuan':['金沙江','雅砻江','大渡河','岷江','沱江','嘉陵江','青衣江'],'gansu':['黄河','渭河','泾河','白龙江','石羊河','黑河','疏勒河']}[PROVINCE]
check('majorRivers',{name:name in waterNames for name in wanted} if all(name in waterNames for name in wanted) else False,{name:name in waterNames for name in wanted})
tiles=load('data/dem/tiles.json');tileRows=tiles['tiles'];check('demCompleteRectangle',len(tileRows)==(tiles['x1']-tiles['x0']+1)*(tiles['y1']-tiles['y0']+1) and tiles['zoom']==9,len(tileRows))
bad=[]
for t in tileRows:
 p=ROOT/'data'/'dem'/t['file']
 if not p.is_file() or not t['file'].endswith('.png'):bad.append(t['file']);continue
 if 'sha256' in t and hashlib.sha256(p.read_bytes()).hexdigest()!=t['sha256']:bad.append(t['file'])
check('demRealBytesAndHashes',not bad,bad)
extract=(ROOT/'scripts/build_data.py').read_text(encoding='utf-8');block=extract[extract.index('def _tlat('):extract.index('# ---------------------------------------------------------------- 行政边界（转 WGS84）')];ns={'math':math};exec(block,ns)
regions=[]
for f in load('data/geo/'+PROVINCE+'_full.json')['features']:
 g=ns['conv_geom'](f['geometry']);polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
 shape=unary_union([Polygon(p[0],p[1:]).buffer(0) for p in polys]).buffer(0)
 regions.append({'name':f['properties'].get('name',''),'polygons':shape})
locationRows=[]
for s in sites:
 c=coords.get(s['id'],{});pt=Point(c.get('lng',0),c.get('lat',0));districts=[r['name'] for r in regions if r['polygons'].buffer(.002).covers(pt)]
 locationRows.append({'id':s['id'],'name':s['name'],'lng':c.get('lng'),'lat':c.get('lat'),'declaredCity':c.get('city',s['city']),'district':districts,'source':c.get('coordSource'),'accuracy':c.get('notes')})
check('coordsInProvince',all(x['district'] for x in locationRows),[x['id'] for x in locationRows if not x['district']])
report.update({'locations':locationRows,'photoEvidence':photosReport,'osmLayers':layers,'requiredWater':{n:n in waterNames for n in wanted},'pass':not report['issues']})
(ROOT/'research'/'geometry-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(PROVINCE,'独立输入审计',report['pass'],report['issues'])
raise SystemExit(bool(report['issues']))
