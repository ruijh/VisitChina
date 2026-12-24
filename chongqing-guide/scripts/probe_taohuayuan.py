import json,time,urllib.parse,urllib.request
from pathlib import Path
R=Path(r'E:/3D地图/chongqing-guide')
for layer in ('park','place','mountain_peak','water_name'):
  fs=json.loads((R/f'data/geo/osm_map_{layer}.json').read_text('utf-8'))['features']
  for f in fs:
    n=f['props'].get('name') or ''
    if any(k in n for k in ('桃花源','酉州','仙女','伏羲','喀斯特')):
      c=f.get('points') or [f['polygons'][0][0][0]] if f['type']!=2 else [f['lines'][0][0]]
      print(layer,n,f['props'].get('class'),c[0])
UA={'User-Agent':'ChongqingTravelMap/1.0 (research)'}
for t in ['酉阳桃花源','桃花源国家森林公园','酉州古城','仙女山国家森林公园','武隆喀斯特','武隆喀斯特旅游区']:
  u='https://zh.wikipedia.org/w/api.php?action=query&prop=coordinates&redirects=1&format=json&titles='+urllib.parse.quote(t)
  req=urllib.request.Request(u,headers=UA)
  try:
    with urllib.request.urlopen(req,timeout=25) as r: j=json.loads(r.read().decode('utf-8'))
    for pid,p in j['query']['pages'].items(): print('WIKI',t,'->',p.get('title'),(p.get('coordinates') or [{}])[0],'missing' if 'missing' in p else '')
  except Exception as e: print('WIKIERR',t,repr(e)[:60])
  time.sleep(0.3)
for q in ['酉州古城','酉阳桃花源广场','桃花源广场 酉阳','仙女山镇 武隆','武隆喀斯特旅游区']:
  time.sleep(1.1)
  u='https://nominatim.openstreetmap.org/search?format=jsonv2&limit=3&countrycodes=cn&accept-language=zh-CN&viewbox=105.28,32.21,110.20,28.16&bounded=1&q='+urllib.parse.quote(q)
  try:
    req=urllib.request.Request(u,headers=UA)
    with urllib.request.urlopen(req,timeout=25) as r: j=json.loads(r.read().decode('utf-8'))
    for h in j[:3]: print('NOM',q,'|',round(float(h['lat']),5),round(float(h['lon']),5),h.get('osm_type')+'/'+str(h.get('osm_id')),h.get('category')+'/'+h.get('type'),h.get('display_name','')[:34])
  except Exception as e: print('NOMERR',q,repr(e)[:60])