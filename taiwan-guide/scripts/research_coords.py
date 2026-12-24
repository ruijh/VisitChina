import json,time,urllib.parse,urllib.request,urllib.error,datetime,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1]; O=R/'research'/'raw'/'nominatim'; O.mkdir(parents=True,exist_ok=True)
specs=json.loads((R/'research'/'station-specs.json').read_text(encoding='utf8'))
log=[]
for s in specs:
    q={'q':s['query'],'format':'jsonv2','addressdetails':'1','extratags':'1','namedetails':'1','limit':'5'}
    url='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode(q)
    path=O/(s['id']+'.json')
    if not path.exists():
        for i in range(4):
            try:
                req=urllib.request.Request(url,headers={'User-Agent':'TaiwanGuideCoordinateResearch/1.0 (local verified cultural guide)','Accept':'application/json','Accept-Encoding':'identity'})
                with urllib.request.urlopen(req,timeout=60) as res:
                    body=res.read(); status=res.status; headers=dict(res.headers)
                path.write_bytes(body)
                log.append({'id':s['id'],'url':url,'status':status,'headers':headers,'sha256':hashlib.sha256(body).hexdigest(),'fetchedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
                break
            except Exception as e:
                log.append({'id':s['id'],'url':url,'error':str(e),'attempt':i+1,'at':datetime.datetime.now(datetime.timezone.utc).isoformat()})
                if i==3: break
                time.sleep(3*(i+1))
        time.sleep(1.2)
    else: log.append({'id':s['id'],'url':url,'cached':True,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    try: data=json.loads(path.read_text(encoding='utf8'))
    except Exception: continue
    print(s['id'],[(x.get('osm_type'),x.get('osm_id'),round(float(x['lat']),5),round(float(x['lon']),5),x.get('display_name','')[:90]) for x in data],flush=True)
(R/'research'/'nominatim-request-log.json').write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf8')
