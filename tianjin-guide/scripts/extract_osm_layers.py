# -*- coding: utf-8 -*-
"""Convert actual decoded OpenFreeMap MVT extent coords to WGS84 and clip Tianjin."""
import json,math
from pathlib import Path
from shapely.geometry import Point,LineString,MultiLineString,mapping,shape,box
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[1]
meta=json.loads((R/'data/ofm/version-tiles.json').read_text(encoding='utf-8'))
province=shape(json.loads((R/'data/boundary/normalized-wgs84.json').read_text(encoding='utf-8'))['province'])
region=province.buffer(1.0e-9) # retain shared DataV coastline vertices; no broad bbox substitution
def ll(t,x,y,extent):
    wx=(t['x']+x/extent)/2**t['z'];wy=(t['y']+y/extent)/2**t['z']
    return [round(wx*360-180,8),round(math.degrees(math.atan(math.sinh(math.pi*(1-2*wy)))),8)]
def coords(g,t,extent):
    typ=g['type'];c=g['coordinates']
    if typ=='Point':return ll(t,*c,extent)
    if typ in ('LineString','MultiPoint'):return [ll(t,*p,extent) for p in c]
    if typ in ('Polygon','MultiLineString'):return [[ll(t,*p,extent) for p in part] for part in c]
    if typ=='MultiPolygon':return [[[ll(t,*p,extent) for p in ring] for ring in part] for part in c]
    raise ValueError('Unsupported '+typ)
def segments(g):
    if g.geom_type=='LineString':return [g]
    if g.geom_type=='MultiLineString':return list(g.geoms)
    return []
waterways={};points={}
raw=0
for t in meta['tiles']:
    import mapbox_vector_tile
    tile=mapbox_vector_tile.decode((R/t['file']).read_bytes())
    for col in ['waterway','water_name','park','mountain_peak','place']:
        for f in tile.get(col,{}).get('features',[]):
            prop=f.get('properties',{});name=prop.get('name:zh') or prop.get('name') or prop.get('name:nonlatin')
            if not name:continue
            m={'type':f['geometry']['type'],'coordinates':coords(f['geometry'],t,tile[col]['extent'])}
            habitat=shape(m)
            if col=='waterway':
                if prop.get('brunnel') in ('tunnel','covered'):continue
                clipped=habitat.intersection(region)
                for line in segments(clipped):
                    if line.length<.012:continue
                    key=(f.get('id',name),tuple(round(x,4) for pt in line.coords for x in pt))
                    cs=[[round(x,7),round(y,7)] for x,y in line.coords]
                    previous=waterways.get(key)
                    if not previous or len(cs)>len(previous['lines'][0]):waterways[key]={'name':name,'osmType':'way','osmId':f.get('id'),'class':prop.get('class','stream'),'lines':[cs],'tile':t['file'],'intermittent':bool(prop.get('intermittent'))}
            elif habitat.geom_type=='Point' and province.covers(habitat):
                cls=prop.get('class','place')
                if col=='water_name' and cls not in ['lake','reservoir','sea','ocean','bay','river']:cls='river'
                if col=='park':cls='park'
                key=(col,name,round(habitat.x,4),round(habitat.y,4))
                pp={'name':name,'lng':habitat.x,'lat':habitat.y,'cls':cls,'tier':2 if cls in ('village','locality','suburb','neighbourhood','quarter','farm','isolated_dwelling') else 1,'rank':prop.get('rank',10),'osmId':f.get('id'),'osmElementType':col,'sourceTile':t['file']}
                if prop.get('ele') not in (None,''):pp['ele']=prop['ele']
                pp['note']='OpenStreetMap WGS84点位；公园是OSM代表标注点，不是门区或游客中心'
                if key not in points or prop.get('rank',99)<points[key].get('rank',99):points[key]=pp
waterList=[]
for r in waterways.values():
    r['tier']=1 if r['class']=='river' else (2 if r['class'] in ['stream','canal'] else 3)
    line=LineString(max(r['lines'],key=lambda c:LineString(c).length))
    mid=line.interpolate(line.length/2);end=line.interpolate(min(line.length,max(0,line.length/2+1000)))
    r['label']={'lng':mid.x,'lat':mid.y,'bx':end.x,'bz':end.y}
    waterList.append(r)
labels=[]
for col,name in [('water_name','河流湖泊'),('mountain_peak','山峰'),('park','公园保护区'),('place','地名')]:
    group=[p for p in points.values() if p['osmElementType']==col]
    group.sort(key=lambda p:(p['rank'],p['name']))
    # Real subset only; preserves remote peaks/parks and meaningful named places at multiple zooms.
    n={'water_name':130,'mountain_peak':100,'park':70,'place':100}[col]
    labels.extend(group[:n])
for r in waterList:
    label=r.pop('label');labels.append({**label,'name':r['name'],'cls':'river','tier':r['tier'],'rank':0,'osmElementType':'waterway','osmId':r['osmId'],'note':'OSM河线内点，非另行假定位置'})
report={'source':meta['source'],'releaseTileTemplate':meta['releaseTileTemplate'],'retrievedAt':meta['retrievedAt'],'attribution':'OpenFreeMap © OpenMapTiles Data © OpenStreetMap contributors (ODbL)','licenseURL':'https://www.openstreetmap.org/copyright','tileIndex':'data/ofm/version-tiles.json','tileCount':meta['decodedCount'],'tileRequired':meta['requiredCount'],'decoded':meta['decodedCount']==42,'datum':'WGS84','clipping':'WGS84 DataV-transformed municipality geometry (including detachment); holes and MultiPolygon components preserved','counts':{'waterFeatures':len(waterList),'waterSegments':sum(len(v['lines']) for v in waterList),'namedPoints':len(labels),'river':sum(p['cls']=='river' for p in labels),'peak':sum(p['osmElementType']=='mountain_peak' for p in labels),'park':sum(p['cls']=='park' for p in labels),'place':sum(p['osmElementType']=='place' for p in labels)},'rivers':waterList,'labels':labels}
assert report['decoded'] and report['counts']['waterSegments']>0 and report['counts']['river']>0 and report['counts']['peak']>0 and report['counts']['park']>0 and report['counts']['place']>0
assert all(province.covers(Point(p['lng'],p['lat'])) for p in labels)
report['placeCoverageNote']='z10实际MVT中class=place的数据多为hex格中心聚合标态，不是20站精准坐标；保留OSM类别并按展示阈值抽稀。'
(R/'data/ofm/derived.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report['counts'],ensure_ascii=False));print('water names',sorted(set(r['name'] for r in waterList))[:80]);print('peaks',[p['name'] for p in labels if p['osmElementType']=='mountain_peak'][:20])
