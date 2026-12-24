"""Stage provenance-first Commons and OSM research; no automatic 'checked' claims."""
import concurrent.futures,json,urllib.parse,datetime
from pathlib import Path
from http_utils import ROOT, request

CONFIG=json.loads((ROOT/'research/stations.json').read_text(encoding='utf-8'))
ATTRACTIONS=json.loads((ROOT/'data/attractions.json').read_text(encoding='utf-8'))['attractions']

def get_json(url):
    raw,_,status,_=request(url,timeout=100)
    if status!=200: raise ValueError(status)
    return json.loads(raw)

def commons(item):
    q=item['commonsQuery']
    params={'action':'query','format':'json','generator':'search','gsrsearch':q,'gsrnamespace':6,'gsrlimit':10,'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1400,'coprop':'type|name|dim|country|globe'}
    url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params)
    data=get_json(url)
    (ROOT/'research/raw').mkdir(parents=True,exist_ok=True)
    (ROOT/'research/raw'/('commons-'+item['id']+'.json')).write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    out=[]
    for p in data.get('query',{}).get('pages',{}).values():
        ii=(p.get('imageinfo') or [{}])[0]
        if not ii.get('url'): continue
        md=ii.get('extmetadata',{})
        out.append({'index':p.get('index',9999),'title':p['title'],'file':urllib.parse.unquote(ii['url'].rsplit('/',1)[-1]),'page':ii.get('descriptionurl'),'original_url':ii.get('url'),'thumb_url':ii.get('thumburl'),'decoded_size':[ii.get('width'),ii.get('height')],'mime':ii.get('mime'),'metadata':{k:v.get('value') for k,v in md.items()},'coordinates':p.get('coordinates')})
    out.sort(key=lambda x:x['index'])
    return {'query':q,'candidates':out}

def osm(item):
    if not item.get('osmQuery'): return {'status':'supplement_required','note':'No unambiguous machine query configured; not verified.'}
    query='[out:json][timeout:70];('+item['osmQuery']+');out tags center 40;'
    url='https://overpass-api.de/api/interpreter?'+urllib.parse.urlencode({'data':query})
    raw,_,_,_=request(url,timeout=100)
    raw_path=ROOT/'research/raw/osm'/f"{item['id']}.json"
    raw_path.parent.mkdir(parents=True,exist_ok=True); raw_path.write_bytes(raw)
    data=json.loads(raw)
    elements=[]
    for el in data.get('elements',[]):
        if el['type']=='node': pt=[el['lon'],el['lat']]
        elif 'center' in el: pt=[el['center']['lon'],el['center']['lat']]
        else: continue
        elements.append({'type':el['type'],'osmId':el['id'],'url':f"https://www.openstreetmap.org/{el['type']}/{el['id']}",'center':pt,'tags':el.get('tags',{})})
    return {'status':'candidate_only','query':query,'raw':str(raw_path.relative_to(ROOT)).replace('\\','/'),'elements':elements}

def work(item):
    rec={'id':item['id'],'name':next(a['name'] for a in ATTRACTIONS if a['id']==item['id']),'scope':item['scope'],'scopeNote':item['scopeNote'],'checks':item['checks'],'commons':{},'osm':{},'checked':False}
    for name,fn in [('commons',commons),('osm',osm)]:
        try: rec[name]=fn(item)
        except Exception as e: rec[name]={'error':repr(e)}
    return rec

with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
    results=list(pool.map(work,CONFIG))
results.sort(key=lambda r:r['id'])
calendar=datetime.datetime.now(datetime.timezone.utc).isoformat()
path=ROOT/'research/raw/candidate-research.json'
path.parent.mkdir(parents=True,exist_ok=True)
path.write_text(json.dumps({'retrievedAt':calendar,'status':'candidates_require_visual_and_location_review','items':results},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'file':str(path.relative_to(ROOT)).replace('\\','/'),'counts':{r['id']:{'images':len(r['commons'].get('candidates',[])),'osm':len(r['osm'].get('elements',[])),'error':[r[k].get('error') for k in ('commons','osm') if r[k].get('error')]} for r in results}},ensure_ascii=False,indent=2))
