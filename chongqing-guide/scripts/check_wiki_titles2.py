import json,time,urllib.parse,urllib.request
from pathlib import Path
R=Path(r'E:/3D地图/chongqing-guide')
UA={'User-Agent':'ChongqingTravelMap/1.0 (research; offline travel map)'}
ts=['金佛山','巫山小三峡','小小三峡','白帝城','白帝城 (重庆市)','丰都名山','豐都鬼城','瞿塘峽','酉阳土家族苗族自治县','桃花源国家森林公园']
u='https://zh.wikipedia.org/w/api.php?action=query&redirects=1&format=json&titles='+urllib.parse.quote('|'.join(ts))
got=None
for att in range(6):
  try:
    req=urllib.request.Request(u,headers=UA)
    with urllib.request.urlopen(req,timeout=30) as r: j=json.loads(r.read().decode('utf-8'))
    got=j; break
  except Exception as e: print('ERR',repr(e)[:50]); time.sleep(6+att*3)
if got:
  res=[{'title':p['title'],'exists':'missing' not in p,'pageid':p.get('pageid')} for p in got['query']['pages'].values()]
  print(res)
  p=R/'research/wiki-title-check.json'
  extra={'batch2':res}; (R/'research/wiki-title-check2.json').write_text(json.dumps(extra,ensure_ascii=False,indent=1),'utf-8')
else: print('NO_RESPONSE')