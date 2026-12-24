import json,urllib.parse,urllib.request
def get(u):
  req=urllib.request.Request(u,headers={'User-Agent':'ChongqingTravelMap/1.0 (research; contact local)'})
  with urllib.request.urlopen(req,timeout=30) as r: return r.read().decode('utf-8','replace')
for name,u in [('wiki','https://zh.wikipedia.org/w/api.php?action=query&prop=coordinates&redirects=1&format=json&titles='+urllib.parse.quote('洪崖洞')),('nominatim','https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&countrycodes=cn&q='+urllib.parse.quote('洪崖洞 重庆市'))]:
  try:
    t=get(u); print(name,'OK',t[:300])
  except Exception as e: print(name,'FAIL',repr(e)[:200])