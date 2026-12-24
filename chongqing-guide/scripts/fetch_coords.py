import json,time,urllib.parse,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parents[1]
seeds=json.loads((R/'scripts/stations_seed.json').read_text('utf-8'))
UA={'User-Agent':'ChongqingTravelMap/1.0 (research; offline travel map)'}
def get(u):
  req=urllib.request.Request(u,headers=UA)
  with urllib.request.urlopen(req,timeout=30) as r: return json.loads(r.read().decode('utf-8','replace'))
out=[]; last=0
for s in seeds:
  rec={'id':s['id'],'name':s['name'],'wiki':[],'nominatim':[]}
  for t in s['wiki']:
    try:
      u='https://zh.wikipedia.org/w/api.php?action=query&prop=coordinates&redirects=1&format=json&titles='+urllib.parse.quote(t)
      j=get(u); pages=j.get('query',{}).get('pages',{})
      for pid,p in pages.items():
        c=(p.get('coordinates') or [{}])[0]
        rec['wiki'].append({'query':t,'pageid':pid,'title':p.get('title'),'lat':c.get('lat'),'lon':c.get('lon')})
    except Exception as e: rec['wiki'].append({'query':t,'error':repr(e)[:120]})
    time.sleep(0.3)
  for q in s['nominatim']:
    try:
      wait=1.2-(time.time()-last)
      if wait>0: time.sleep(wait)
      u='https://nominatim.openstreetmap.org/search?format=jsonv2&limit=3&countrycodes=cn&accept-language=zh-CN&q='+urllib.parse.quote(q)
      j=get(u); last=time.time()
      for h in j[:3]: rec['nominatim'].append({'query':q,'lat':float(h['lat']),'lon':float(h['lon']),'osm_type':h.get('osm_type'),'osm_id':h.get('osm_id'),'category':h.get('category'),'type':h.get('type'),'display_name':h.get('display_name','')[:70]})
    except Exception as e: rec['nominatim'].append({'query':q,'error':repr(e)[:120]})
  out.append(rec)
(R/'research/coords-raw.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf-8')
for r in out:
  w=[(x.get('title'),x.get('lat'),x.get('lon')) for x in r['wiki'] if x.get('lat') is not None]
  n=[(x.get('lat'),x.get('lon'),str(x.get('osm_type'))+'/'+str(x.get('osm_id')),x.get('display_name','')[:26]) for x in r['nominatim'] if 'lat' in x][:2]
  print(r['id'],'| W:',w[:1],'| N:',n[:2])
print('DONE')