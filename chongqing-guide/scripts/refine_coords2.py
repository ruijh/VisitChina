import json,time,urllib.parse,urllib.request
from pathlib import Path
from shapely.geometry import shape,Point
R=Path(__file__).resolve().parents[1]
prov=shape(json.loads((R/'data/boundary/chongqing_province_wgs84.geojson').read_text('utf-8'))['features'][0]['geometry'])
qs=['仙女山','仙女山国家森林公园','仙女山大草原','金佛山','金佛山国家森林公园','金佛山自然保护区','酉阳桃花源','桃花源 (酉阳)','酉州古城','丰都名山','丰都鬼城名山风景区','白帝城风景区','巫山小三峡游客中心']
UA={'User-Agent':'ChongqingTravelMap/1.0 (research; offline travel map)'}
out=[]; last=0
for q in qs:
  wait=1.15-(time.time()-last)
  if wait>0: time.sleep(wait)
  try:
    u='https://nominatim.openstreetmap.org/search?format=jsonv2&limit=4&countrycodes=cn&accept-language=zh-CN&viewbox=105.28,32.21,110.20,28.16&bounded=1&q='+urllib.parse.quote(q)
    req=urllib.request.Request(u,headers=UA)
    with urllib.request.urlopen(req,timeout=30) as r: j=json.loads(r.read().decode('utf-8','replace'))
    last=time.time()
    for h in j[:4]: out.append({'q':q,'lat':round(float(h['lat']),5),'lon':round(float(h['lon']),5),'osm':h.get('osm_type')+'/'+str(h.get('osm_id')),'cls':h.get('category')+'/'+h.get('type'),'name':h.get('display_name','')[:48]})
  except Exception as e: out.append({'q':q,'error':repr(e)[:80]})
(R/'research/coords-refine2.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf-8')
for x in out:
  if 'lat' in x: print(x['q'],'|',x['lat'],x['lon'],x['osm'],x['cls'],'IN' if prov.contains(Point(x['lon'],x['lat'])) else 'OUT',x['name'][:32])
print('rows',len(out))