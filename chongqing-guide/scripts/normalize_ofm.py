import json,math,gzip
from pathlib import Path
from shapely.geometry import shape, Point, LineString, Polygon, MultiLineString, MultiPolygon
from shapely.ops import transform as shp_transform
ROOT=Path(__file__).resolve().parents[1]; GEO=ROOT/'data/geo'
KEEP=['place','water','waterway','water_name','mountain_peak','park']
prov=shape(json.loads((ROOT/'data/boundary/chongqing_province_wgs84.geojson').read_text('utf-8'))['features'][0]['geometry'])
provb=prov.buffer(0.0015)
tj=json.loads((ROOT/'data/ofm/tiles.json').read_text('utf-8')); tiles=tj['tiles']
import mapbox_vector_tile
agg={k:[] for k in KEEP}; stats={k:{'raw':0,'clipped':0,'dropped':0} for k in KEEP}
def props(p):
  return {k:p[k] for k in ('name','name:zh','name:en','class','subclass','ele','rank','kind','water','waterway','natural','place','tourism','leisure','landuse') if p.get(k) not in (None,'')}
for t in tiles:
  raw=(ROOT/'data/ofm'/t['file']).read_bytes()
  if raw[:2]==b'\x1f\x8b': raw=gzip.decompress(raw)
  z=t['z']; zz=2**z
  for lname,layer in mapbox_vector_tile.decode(raw,y_coord_down=True).items():
    if lname not in agg: continue
    ex=layer['extent']
    def c(p):
      lon=(t['x']+p[0]/ex)/zz*360-180
      lat=math.degrees(2*math.atan(math.exp(math.pi-2*math.pi*(t['y']+p[1]/ex)/zz))-math.pi/2)
      return (lon,lat)
    for f in layer['features']:
      stats[lname]['raw']+=1; g=f['geometry']; tt=g['type']; cc=g['coordinates']; pr=props(f['properties'])
      out=None
      if tt=='Point':
        pt=Point(c(cc))
        if prov.contains(pt): out={'type':1,'points':[[round(pt.x,6),round(pt.y,6)]],'props':pr}
      elif tt in ('LineString','MultiPoint'):
        ls=LineString([c(q) for q in cc]); cl=ls.intersection(prov)
        segs=list(cl.geoms) if cl.geom_type=='MultiLineString' else ([cl] if cl.geom_type=='LineString' else [])
        segs=[[[round(x,6),round(y,6)] for x,y in s.coords] for s in segs if s.length>0 and len(s.coords)>=2]
        if segs: out={'type':2,'lines':segs,'props':pr}
      elif tt=='MultiLineString':
        segs=[]
        for rr in cc:
          cl=LineString([c(q) for q in rr]).intersection(prov)
          for s in (cl.geoms if cl.geom_type=='MultiLineString' else ([cl] if cl.geom_type=='LineString' else [])):
            if s.length>0 and len(s.coords)>=2: segs.append([[round(x,6),round(y,6)] for x,y in s.coords])
        if segs: out={'type':2,'lines':segs,'props':pr}
      elif tt=='Polygon':
        pg=Polygon([c(q) for q in cc[0]],[ [c(q) for q in h] for h in cc[1:] ]); cl=pg.intersection(prov)
        polys=[p for p in (cl.geoms if cl.geom_type=='MultiPolygon' else [cl]) if p.geom_type=='Polygon' and p.area>0]
        rs=[[[[round(x,6),round(y,6)] for x,y in p.exterior.coords]]+[[[round(x,6),round(y,6)] for x,y in h.coords] for h in p.interiors] for p in polys]
        if rs: out={'type':3,'polygons':rs,'props':pr}
      elif tt=='MultiPolygon':
        rs=[]
        for pp in cc:
          pg=Polygon([c(q) for q in pp[0]],[[c(q) for q in h] for h in pp[1:]]); cl=pg.intersection(prov)
          for p in (cl.geoms if cl.geom_type=='MultiPolygon' else [cl]):
            if p.geom_type=='Polygon' and p.area>0: rs.append([[[round(x,6),round(y,6)] for x,y in p.exterior.coords]]+[[[round(x,6),round(y,6)] for x,y in h.coords] for h in p.interiors])
        if rs: out={'type':3,'polygons':rs,'props':pr}
      if out: agg[lname].append(out); stats[lname]['clipped']+=1
      else: stats[lname]['dropped']+=1
dists={f['properties']['name'] for f in json.loads((ROOT/'data/boundary/chongqing_districts_wgs84.geojson').read_text('utf-8'))['features']}|{'重庆市','重庆','彭水县','石柱县','秀山县','酉阳县','万盛区','两江新区','重庆高新区'}
seen=set(); kept=[]; nonlocal_names=set(); dd=0; nd=0
for f in agg['place']:
  p=f['props']; key=(p.get('name'),f['points'][0][0],f['points'][0][1])
  if key in seen: dd+=1; continue
  seen.add(key)
  if p.get('class') in ('city','state') and p.get('name') not in dists: nd+=1; nonlocal_names.add(p.get('name')); continue
  kept.append(f)
agg['place']=kept
place_filter={'dedup_removed':dd,'nonlocal_admin_label_removed':nd,'nonlocal_admin_names':sorted(x for x in nonlocal_names if x),'rule':'display-level: dedupe identical place labels; drop class=city/state labels whose name is not one of Chongqing 38 districts or 重庆市'}
audit={'province':'重庆市','source':'OpenFreeMap planet (live TileJSON) z10 MVT -> WGS-84 -> clipped to Chongqing boundary; © OpenStreetMap contributors, ODbL','tiles_template':tj.get('tiles_template'),'tile_count':len(tiles),'place_display_filter':place_filter,'layers':{}}
for k,v in agg.items():
  doc={'source':audit['source'],'layer':k,'features':v}
  (GEO/('osm_map_'+k+'.json')).write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':')),'utf-8')
  outside=0; total=0; named=0
  for f in v:
    if f['props'].get('name'): named+=1
    geoms=[]
    if f['type']==1: geoms=[Point(f['points'][0])]
    elif f['type']==2: geoms=[LineString(l) for l in f['lines']]
    else:
      for poly in f['polygons']: geoms.append(Polygon(poly[0],poly[1:]))
    for gm in geoms:
      total+=1
      if not provb.covers(gm): outside+=1
  stats[k].update({'features':len(v),'geoms':total,'outside_province':outside,'named':named})
  audit['layers'][k]=stats[k]
audit['checks']={'all_layers_present':all(len(agg[k])>0 for k in KEEP),'outside_province_total':sum(s['outside_province'] for s in stats.values()),'total_features':sum(s['features'] for s in stats.values()),'named_features':sum(s['named'] for s in stats.values())}
(GEO/'osm-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=1),'utf-8')
print(json.dumps(audit['checks'],ensure_ascii=False))
for k in KEEP: print(k,stats[k])
print('DONE')