import json,urllib.request,urllib.parse,concurrent.futures
qs=['鸽子窝公园','百里峡','嶂石岩风景区','白石山风景区','太舞滑雪小镇','轿楼殿','桥楼殿','苍岩山福庆寺','崆山白云洞','广府古城']
def it(q):
 url='https://nominatim.openstreetmap.org/search?format=json&limit=12&accept-language=zh&countrycodes=cn&q='+urllib.parse.quote(q)
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'hebei-guide-offline-map/1.0'}),timeout=90) as f:d=json.load(f)
  return q,[(x.get('name'),x.get('lat'),x.get('lon'),x.get('type'),x.get('class'),x.get('osm_type'),x.get('osm_id'),x.get('display_name')) for x in d]
 except Exception as e:return q,repr(e)
with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
 for q,d in ex.map(it,qs):print(q,d,flush=True)
