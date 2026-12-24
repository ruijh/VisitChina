import json,urllib.parse,urllib.request,time,datetime,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1]; O=R/'research'/'raw'/'nominatim'; log=[]
for s in json.loads((R/'research'/'station-specs.json').read_text(encoding='utf8')):
 for j,q in enumerate(s.get('replacementQueries',[]),1):
  url='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode({'q':q,'format':'jsonv2','addressdetails':1,'extratags':1,'namedetails':1,'limit':5})
  fp=O/(s['id']+'-retry-'+str(j)+'.json')
  if not fp.exists():
   try:
    req=urllib.request.Request(url,headers={'User-Agent':'TaiwanGuideCoordinateResearch/1.0','Accept-Encoding':'identity'})
    with urllib.request.urlopen(req,timeout=60) as res: b=res.read(); code=res.status; headers=dict(res.headers)
    fp.write_bytes(b); log.append({'id':s['id'],'query':q,'url':url,'http':code,'headers':headers,'retrievedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()})
   except Exception as e: log.append({'id':s['id'],'query':q,'url':url,'error':str(e)}); time.sleep(3); continue
   time.sleep(1.2)
  log.append({'id':s['id'],'query':q,'file':fp.name,'sha256':hashlib.sha256(fp.read_bytes()).hexdigest()})
  data=json.loads(fp.read_text(encoding='utf8'))
  print(s['id'],q,[(x['osm_type'],x['osm_id'],round(float(x['lat']),5),round(float(x['lon']),5),x['display_name'][:85]) for x in data],flush=True)
(R/'research'/'nominatim-retry-log.json').write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf8')
