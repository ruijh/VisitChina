# -*- coding: utf-8 -*-
import requests, json, time
S=requests.Session(); S.headers.update({'User-Agent':'Guangdong20StopOfflineMap/1.0 (POI coordinate research)'})
names=['南华寺','鼎湖山','孙中山故居','连州地下河','自力村','泰安楼','湖光岩','梅关古道','罗浮山','七星岩','万绿湖','南澳岛','广济桥','珠海渔女','大鹏所城','佛山祖庙','丹霞山','陈家祠','广州塔','惠州西湖','开平碉楼','孙中山故里']
regex='|'.join(names)
q='[out:json][timeout:90];(nwr["name"~"%s"](20.0,109.5,25.7,117.5););out center tags;'%regex
out=None
for ep in ['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter']:
    try:
        r=S.post(ep,data={'data':q},timeout=120)
        print(ep,r.status_code,len(r.content),r.text[:100].replace('\n',' '),flush=True)
        if r.status_code==200:
            out=r.json(); break
    except Exception as e:
        print('ERR',ep,repr(e),flush=True)
if out:
    open(r'E:\3D地图\guangdong-guide\data\geo\overpass-poi-research.json','w',encoding='utf-8').write(json.dumps(out,ensure_ascii=False,indent=2))
    els=out.get('elements',[]); print('elements',len(els))
    for e in els:
        t=e.get('tags',{}); c=e.get('center') or {'lat':e.get('lat'),'lon':e.get('lon')}
        print(e['type'],e['id'],t.get('name'),t.get('name:en',''),t.get('tourism',''),t.get('historic',''),t.get('natural',''),t.get('leisure',''),t.get('amenity',''),round(c['lat'],6) if c.get('lat') else None,round(c['lon'],6) if c.get('lon') else None,flush=True)
