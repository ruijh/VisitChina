# -*- coding: utf-8 -*-
"""Download and validate independent Shanxi DataV originals + Terrarium z9 tiles."""
from pathlib import Path
import concurrent.futures, hashlib, json, math, time
from PIL import Image
from research_sources import get
ROOT=Path(__file__).resolve().parents[1]
GEO=ROOT/'data'/'geo';DEM=ROOT/'data'/'dem';REP=ROOT/'research'
GEO.mkdir(parents=True,exist_ok=True);DEM.mkdir(parents=True,exist_ok=True)
manifest={'adcode':140000,'datum':'GCJ-02 (unmodified originals)','features':[]}
def download(url,dest,validate=None):
    if dest.is_file():
        b=dest.read_bytes()
    else:
        b=get(url)
    if validate:validate(b)
    if not dest.is_file():dest.write_bytes(b)
    return {'url':url,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def jsonval(b):json.loads(b)
for rel,adc,full in [('shanxi_full.json',140000,'full'),('shanxi_outline.json',140000,'')]:
    url='https://geo.datav.aliyun.com/areas_v3/bound/'+str(adc)+('_full' if full else '')+'.json'
    row=download(url,GEO/rel,jsonval);row['feature_count']=len(json.loads((GEO/rel).read_bytes()).get('features',[]));manifest[rel]=row
    print(rel,row['feature_count'],flush=True)
full=json.loads((GEO/'shanxi_full.json').read_text('utf-8'))
for f in full['features']:
    adc=f['properties']['adcode'];rel='pref_'+str(adc)+'.json'
    row=download('https://geo.datav.aliyun.com/areas_v3/bound/'+str(adc)+'_full.json',GEO/rel,jsonval)
    row['adcode']=adc;row['name']=f['properties']['name'];row['feature_count']=len(json.loads((GEO/rel).read_bytes()).get('features',[]));manifest['features'].append(row)
    print(row['name'],row['feature_count'],flush=True)
(GEO/'datav_original_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
region=json.loads((ROOT/'data'/'region.json').read_text('utf-8'));xmin,ymin,xmax,ymax=region['bbox']
z=region['terrainZoom'];n=2**z
xy=lambda lon,lat:((lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n)
x0=math.floor(xy(xmin,ymax)[0]);x1=math.floor(xy(xmax,ymax)[0]);y0=math.floor(xy(xmin,ymax)[1]);y1=math.floor(xy(xmin,ymin)[1])
index={'zoom':z,'x0':x0,'x1':x1,'y0':y0,'y1':y1,'source':'Mapzen Terrarium / https://registry.opendata.aws/terrain-tiles/','expected':(x1-x0+1)*(y1-y0+1),'tiles':[]}
def one(pos):
    x,y=pos;dest=DEM/str(z)/str(x)/(str(y)+'.png');dest.parent.mkdir(parents=True,exist_ok=True)
    url='https://s3.amazonaws.com/elevation-tiles-prod/terrarium/'+str(z)+'/'+str(x)+'/'+str(y)+'.png'
    def val(b):
        import io
        with Image.open(io.BytesIO(b)) as im:
            assert im.format=='PNG' and im.size==(256,256);im.load()
    row=download(url,dest,val)
    row.update({'z':z,'x':x,'y':y,'file':str(z)+'/'+str(x)+'/'+str(y)+'.png','decoded_size':[256,256]})
    print('DEM',z,x,y,row['bytes'],flush=True)
    return row
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for row in pool.map(one,[(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)]):index['tiles'].append(row)
    index['complete']=len(index['tiles'])==index['expected']
    (DEM/'tiles.json').write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf-8')
print('DEM',z,'complete:',index['complete'],len(index['tiles']),'/',index['expected'],flush=True)
