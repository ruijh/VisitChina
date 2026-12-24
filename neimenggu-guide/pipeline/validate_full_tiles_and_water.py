import json,sys,collections,time
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from http_utils import ROOT,sha256_bytes
from coordinate import tile_to_lng_lat
import mapbox_vector_tile
ledger=json.loads((ROOT/'data/tiles/ledger.json').read_text(encoding='utf-8'))
count=collections.Counter();good=[];bad=[]
for index,rec in enumerate([r for r in ledger['items'] if r['kind']=='osm']):
    p=ROOT/rec['file']
    b=p.read_bytes() if p.exists() else b''
    if not b:
        good.append(rec);continue
    if sha256_bytes(b)!=rec['sha256']:
        bad.append({**rec,'error':'sha256_mismatch'});continue
    try:
        tile=mapbox_vector_tile.decode(b,default_options={'y_coord_down':True})
        layers={'pbfDecoded':True,'bytes':len(b),'sha256':rec['sha256']}
        for name,body in tile.items():
            layers[name]={'features':len(body['features']),'extent':body['extent']}
            count[name]+=len(body['features']) if isinstance(body['features'],list) else 0
        for f in tile.get('place',{}).get('features',[]):
            if f['geometry']['type']=='Point' and f['properties'].get('name'):
                x,y=f['geometry']['coordinates'];z=rec['z'];ext=tile['place']['extent'];lon,lat=tile_to_lng_lat(rec['x']+x/ext,rec['y']+y/ext,z)
                layers['pointExample']={'name':f['properties']['name'],'lngWgs84':lon,'latWgs84':lat}
        for f in tile.get('water_name',{}).get('features',[]):
            if f['properties'].get('name'):
                layers.setdefault('waterNames',[]).append({'name':f['properties']['name'],'geometry':f['geometry']})
        good.append({**rec,**layers})
        for f in tile.get('water_name',{}).get('features',[]):
            pp=f['properties'];g=f['geometry'];name=pp.get('name') or pp.get('name:zh')
            geom=g['coordinates'];ext=tile['water_name']['extent']
            if not name:continue
            if g['type']=='Point':pts=[geom]
            elif g['type']=='MultiPoint':pts=geom
            else:pts=[]
            for x,y in pts:
                lon,lat=tile_to_lng_lat(rec['x']+x/ext,rec['y']+y/ext,rec['z'])
                good[-1].setdefault('convertedWaterPoints',[]).append({'name':name,'lng':lon,'lat':lat});
    except Exception as e:bad.append({**rec,'error':repr(e)})
report={'ofmPbfEntries':1699,'decodedNonEmpty':len([r for r in good if r.get('pbfDecoded')]),'emptyServerTile':len([r for r in good if r.get('bytes')==0]),'decodeFailures':bad,'layerFeatureCounts':dict(count),'sha256':{}}
for rec in good:
    if rec.get('bytes'):report['sha256'][rec['file']]=rec['sha256']
# Preserve all real lake labels, filter with transformed province then unique.
allWater=[]
for r in good:
    allWater.extend(r.get('convertedWaterPoints',[]))
validPath=ROOT/'data/osm-wgs84.json';result=json.loads(validPath.read_text(encoding='utf-8'))
from shapely.ops import unary_union
from shapely.geometry import shape,Point
boundary=unary_union([shape(f['geometry']) for f in json.loads((ROOT/'data/boundary-wgs84.json').read_text(encoding='utf-8'))['features']])
unique={}
for a in allWater:
    p=Point(a['lng'],a['lat'])
    if not boundary.contains(p):continue
    key=(a['name'],round(a['lng'],5),round(a['lat'],5));unique[key]=a
result['currentAlternativeLakes']=list(unique.values())
(ROOT/'research/openfreemap-full-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
result['lakes']=[dict(name=a['name'],lng=a['lng'],lat=a['lat'],sourceTile='OpenFreeMap water_name z10 WGS84 inverse') for a in sorted(unique.values(),key=lambda r:r['name']) if '湖' in a['name'] or '海' in a['name'] or '淖尔' in a['name']]
(ROOT/'data/osm-wgs84.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(json.dumps({'decoded':report['decodedNonEmpty'],'failures':bad,'lakeLabelCount':len(result['lakes']),'lakes':result['lakes']},ensure_ascii=False,indent=2))
