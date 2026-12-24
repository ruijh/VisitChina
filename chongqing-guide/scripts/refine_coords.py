import json,time,urllib.parse,urllib.request
from pathlib import Path
from shapely.geometry import shape,Point
R=Path(__file__).resolve().parents[1]
prov=shape(json.loads((R/'data/boundary/chongqing_province_wgs84.geojson').read_text('utf-8'))['features'][0]['geometry'])
Q={'hongyadong':['洪崖洞','洪崖洞景区','洪崖洞民俗风貌区'],'liziba':['李子坝站','李子坝轨道交通站','李子坝观景平台'],'sanxiamuseum':['重庆中国三峡博物馆','三峡博物馆'],'zhazidong':['渣滓洞','渣滓洞集中营旧址'],'dazushike':['宝顶山石刻','大足石刻宝顶山','大足石刻游客中心'],'xiannvshan':['仙女山国家森林公园','仙女山景区','仙女山游客中心'],'wushanxiaosanxia':['巫山小三峡','小三峡游客中心','龙门峡'],'youyangtaohuayuan':['酉阳桃花源景区','桃花源景区','酉阳桃花源'],'jinfoshan':['金佛山景区','金佛山游客中心','金佛山西坡'],'wulongtianshengsanqiao':['天生三桥景区','天生三桥游客中心','武隆天生三桥'],'fengduguicheng':['丰都名山景区','丰都鬼城名山','名山景区'],'baidicheng':['白帝城景区','白帝城瞿塘峡','白帝城游客中心'],'ciqikou':['磁器口古镇','磁器口正街'],'nanshanyikeshu':['南山一棵树观景台'],'huguangguiguan':['重庆湖广会馆']}
UA={'User-Agent':'ChongqingTravelMap/1.0 (research; offline travel map)'}
def get(u):
  req=urllib.request.Request(u,headers=UA)
  with urllib.request.urlopen(req,timeout=30) as r: return json.loads(r.read().decode('utf-8','replace'))
out={}; last=0
for sid,qs in Q.items():
  out[sid]=[]
  for q in qs:
    wait=1.15-(time.time()-last)
    if wait>0: time.sleep(wait)
    try:
      u='https://nominatim.openstreetmap.org/search?format=jsonv2&limit=4&countrycodes=cn&accept-language=zh-CN&viewbox=105.28,32.21,110.20,28.16&bounded=1&q='+urllib.parse.quote(q)
      j=get(u); last=time.time()
      for h in j[:4]: out[sid].append({'q':q,'lat':round(float(h['lat']),5),'lon':round(float(h['lon']),5),'osm':h.get('osm_type')+'/'+str(h.get('osm_id')),'cls':h.get('category')+'/'+h.get('type'),'name':h.get('display_name','')[:46]})
    except Exception as e: out[sid].append({'q':q,'error':repr(e)[:80]})
(R/'research/coords-refine.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf-8')
for sid,rows in out.items():
  print('##',sid)
  seen=set()
  for x in rows:
    if 'lat' not in x: continue
    k=(x['lat'],x['lon'])
    if k in seen: continue
    seen.add(k); p=Point(x['lon'],x['lat'])
    print('  ',x['q'],'|',x['lat'],x['lon'],x['osm'],x['cls'],'IN' if prov.contains(p) else 'OUT',x['name'][:30])