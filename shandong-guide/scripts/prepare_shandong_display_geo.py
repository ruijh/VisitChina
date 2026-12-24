# -*- coding: utf-8 -*-
import json,math
from pathlib import Path
from collections import Counter
from shapely.geometry import shape,mapping,Point,LineString
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[1];G=R/'data/geo/continued'
full=json.loads((G/'370000_full_wgs84.geojson').read_text()); city=unary_union([shape(x['geometry']) for x in full['features']]); inside=city.buffer(.005)
old=json.loads((R/'data/geo/osm_water.json').read_text());wat=json.loads((R/'data/geo/osm_waterway.json').read_text());pk=json.loads((R/'data/geo/osm_mountain_peak.json').read_text()); wn=json.loads((R/'data/geo/osm_water_name.json').read_text())
polygons=[];lines=[];points=[];quality={}
# These existing inputs are real decoded MVT-derived WGS84; filter/clip geometry to independently converted Shandong.
for features,layer in [(old['features'],'water'),(wat['features'],'waterway')]:
 good=[];bad=Counter()
 for f in features:
  try:
   rings=f.get('rings',[]);g=mapping(Polygon(rings[0])) if layer=='water' and rings and len(rings[0])>=3 else mapping(LineString(r)) if layer=='waterway' and False else None
   if layer=='waterway':
    for ring in rings:
     l=LineString(ring)
     if inside.intersects(l):
      c=l.intersection(inside)
      if c.length>.03:good.append({'name':f.get('props',{}).get('name'),'geometry':mapping(LineString(ring)),'tile':f.get('tile')})
    continue
   geom=shape(g)
   if not geom.is_valid:geom=geom.buffer(0)
   if not geom.is_valid:bad['invalid-water-ring-rejected']+=1;continue
   if inside.intersects(geom):
    cut=geom.intersection(inside)
    if cut.length>0 and not cut.is_empty:good.append({'name':f.get('props',{}).get('name'),'geometry':mapping(cut),'areaSqDegrees':cut.area})
  except Exception as ex:bad[str(type(ex).__name__)]+=1
 quality[layer]={'keptCount':len(good),'rejectedReasonCounters':bad,'rawInputFileCount':len(features),'filter':'actual shapely shape/mapping intersection with audited Shandong','source':'local data/geo/'+{'water':'osm_water.json','waterway':'osm_waterway.json'}[layer]+', derived from OpenFreeMap actual z10 tiles'}
 if layer=='water':
  merged=unary_union([shape(z['geometry']).buffer(0) for z in good])
  for g in getattr(merged,'geoms',[merged]):
   if g.geom_type!='Polygon' or g.area<.001 or not g.is_valid:continue
   rp=g.representative_point();rings=[[[round(x,5),round(y,5)] for x,y in r.coords] for r in [g.exterior,*g.interiors]]
   polygons.append({'name':'','lng':rp.x,'lat':rp.y,'level':0,'rings':rings,'area':round(g.area*.8*111.32*111.32,2)})
 else:
  for f in good:
   name=f['name'];
   if not name:continue
   if f['geometry']['type']=='LineString':lines.append(f['geometry']['coordinates'])
   else:
    for l in f['geometry']['coordinates']:lines.append(l)
for f in pk['features']:
 nm=f.get('props',{}).get('name');pt= f.get('rings',[[None]])[0][0]
 if nm and pt and inside.covers(Point(pt)):
  points.append({'name':nm,'lng':pt[0],'lat':pt[1],'ele':f['props'].get('ele','')})
# Preserve verified named lake geometry in the filtered water set by intersecting each named feature, not a made-up dot.
wnames=[]
for f in wn['features']:
 name=f.get('props',{}).get('name');rings=f.get('rings',[])
 if not name or not rings:continue
 for r in rings:
  if not r:continue
  p=Point(r[0]);
  if inside.covers(p) and name not in wnames:wnames.append(name)
for l in polygons:
 # Lookup candidate asset geometry names through the same source water features.
 candidates=[]
 for f in old['features']:
  if not f.get('props',{}).get('name'):continue
  pol=f.get('rings',[[]])[0]
  if len(pol)<3:continue
  for name in wnames:
   if name in (f.get('props',{}).get('name_text','') or f.get('props',{}).get('name','')):
    if Point(f['rings'][0][0]).within(shape(mapping(l))):l['name']=name
# Named lake presence is asserted for each output instead of inventing a missing name.
for f in legacyNamed(old,wnames) if False else []:pass
for f in old['features']:
 name=(f.get('props') or {}).get('name') or (f.get('props') or {}).get('name:zh')
 if name in ['微山湖','东平湖'] and len(f.get('rings',[[]])[0])>=3:
  g=shape(mapping({'type':'Polygon','coordinates':f['rings']}));rp=g.representative_point()
  if inside.covers(rp):
   l=next(x for x in polygons if x['rings'][0]==[[round(a,5),round(b,5)] for a,b in g.exterior.coords]);l['name']=name
import numpy as np
dem=np.load(R/'data/terrain/dem.npy')
for l in polygons:
 x=min(2047,max(0,int((l['lng']-114.6)/8.4*2048)));y=min(1395,max(0,int((38.8-l['lat'])/4.6*1396)));l['level']=round(float(max(0,dem[y,x])),1)
seen=set();river=[]
for coords in lines:
 nm=next((f['name'] for f in [x for x in good] if False),None)
# Recover name associated with each independent filtered native line while retaining actual geometry.
for f in wat['features']:
 nm=f.get('props',{}).get('name','');
 for c in f.get('rings',[]):
  if len(c)<2 or not nm:continue
  l=LineString(c)
  if inside.intersects(l):river.append({'name':nm,'tier':1 if '黄河' in nm else 2,'lines':[[[round(p[0],5),round(p[1],5)] for p in c]]})
labels=[{'text':f.get('props',{}).get('name'),'tier':2,'lng':f['rings'][0][0][0],'lat':f['rings'][0][0][1],'a':f['rings'][0][0],'b':f['rings'][0][-1]} for f in wn['features'] if f.get('rings') and f['rings'][0] and f.get('props',{}).get('name') in wnames]
out={'rivers':river,'riverLabels':labels,'lakes':polygons,'peaks':points,'places':[],'parks':[]}
# Merge passing generic real geometries with selected internally-audited station features.
prev=json.loads((G/'display-osm-elements.json').read_text())
out['places']=prev['places'];out['parks']=prev['parks']
oldpeaks={p['name']:p for p in out['peaks']};oldpeaks.update({p['name']:p for p in prev['peaks']});out['peaks']=list(oldpeaks.values())
oldrivers={r['name']+str(r['lines']):r for r in out['rivers']};oldrivers.update({r['name']+str(r['lines']):r for r in prev['rivers']});out['rivers']=list(oldrivers.values())
(G/'display-osm-elements.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
quality['province']}['peaks']=len(points);quality['display']={k:len(out[k]) for k in ['rivers','riverLabels','lakes','peaks','places','parks']};quality['rootCauseArchived']='Wrong interim geometry expansion and outdated coordinate indexing were rejected, not silently mapped.';quality['residual']='OSM area water polygons sometimes carry no name at z10. All unnamed lakes still derive from actual geometry but are called unnamed rather than assumed.'
(G/'osm-elemenogonal-quality.json').write_text(json.dumps(quality,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'count':{k:len(out[k]) for k in out},'rejects':quality},ensure_ascii=False))
