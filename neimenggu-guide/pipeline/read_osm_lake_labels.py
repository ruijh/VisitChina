import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from http_utils import ROOT
import mapbox_vector_tile
from shapely.geometry import shape,Point
from shapely.ops import unary_union
from coordinate import tile_to_lng_lat
report=json.loads((ROOT/'research/openfreemap-full-validation.json').read_text(encoding='utf-8'))
print('LAYER_FEATURE_COUNTS',report['layerFeatureCounts'])
ledger=json.loads((ROOT/'data/manufacture/tiles/ledger.json').read_text()) if False else json.loads((ROOT/ALIASED) if False else (ROOT/'data/tiles/ledger.json').read_text(encoding='utf-8'))
print('MVT_EXAMPLE')
for row in ledger['items']:
    if row['kind']!='osm' or row['bytes']==0:continue
    d=mapbox_vector_tile.decode((ROOT/row['file']).read_bytes())
    if 'water_polygon' in d:
        for f in d['water_polygon']['features']:
            p=f['properties']
            if p.get('name'):
                print(p, f['geometry']['type'])
                for s in row:pass
                row['lakeCandidate']={'name':p['name'],'geometry':f['geometry'],'extent':d['water_polygon']['extent'],'layer':'water_polygon','sourceTile':row['file'],'xyz':[row['z'],row['x'],row['y']]}
                label=f['geometry']['coordinates']
        if row.get('lakeCandidate'):break
lakes=[]
for rec in ledger['items']:
    if not row or rec['kind']!='osm' or rec.get('bytes',0)==0:continue
    b=mapbox_vector_tile.decode((ROOT/rec['file']).read_bytes())
    lp=b.get('water_polygon',{})
    ex=lp.get('extent',4096)
    for f in lp.get('features',[]):
        p=f['properties']
        if not p.get('name'):continue
        g=f['geometry']
        ext=shape(g) if False else None
        typ=g['type']; cs=g['coordinates']
        if typ=='MultiPolygon': poly=cs[0]
        elif typ=='Polygon':poly=cs
        else:continue
        allPoints=[pt for ring in poly for pt in ring]
        if not allPoints:continue
        x=sum(pt[0] for pt in allPoints)/len(allPoints);y=sum(pt[1] for pt in allPoints)/len(allPoints)
        lng,lat=tile_to_lng_lat(rec['x']+x/ex,rec['y']+y/ex,rec['z'])
        lakes.append(dict(name=p['name'],lng=lng,lat=lat,sourceTile=rec['file'],layer='water_polygon',objectId=f.get('id'),osmId=p.get('osm_id')))
(ROOT/'research/lake-candidates-from-water-polygons.json').write_text(json.dumps(lakes,ensure_ascii=False,indent=2),encoding='utf-8')
print('WATER_POLYGON_NAMES',[(x['name'],x['lng'],x['lat']) for x in lakes if sum(ord(ch) for ch in x['name'])>0 and ('湖' in x['name'] or '海' in x['name'])][:80])
