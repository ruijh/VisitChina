# -*- coding: utf-8 -*-
import requests, json, time
S=requests.Session(); S.headers.update({'User-Agent':'Guangdong20StopOfflineMap/1.0 (POI geocoding research)','Accept-Language':'zh-CN'})
qs=['孙中山故居 中山','连州地下河 连州','自力村 开平','南华寺 曲江','鼎湖山 肇庆','泰安楼 大埔','湖光岩 湛江','梅关古道 南雄']
out=[]
for q in qs:
    for att in range(3):
        try:
            r=S.get('https://nominatim.openstreetmap.org/search',params={'q':q,'format':'jsonv2','limit':3,'countrycodes':'cn','addressdetails':1,'extratags':1},timeout=30)
            print(q,r.status_code,len(r.content),flush=True)
            if r.status_code==200 and r.text.lstrip().startswith('['):
                js=r.json(); out.append({'q':q,'results':js})
                for x in js: print('  ',x.get('display_name'),x.get('lat'),x.get('lon'),x.get('class'),x.get('type'),flush=True)
                break
            time.sleep(3*(att+1))
        except Exception as e:
            print('ERR',q,repr(e),flush=True); time.sleep(3*(att+1))
    time.sleep(1.3)
open(r'E:\3D地图\guangdong-guide\data\geo\nominatim-poi-research.json','w',encoding='utf-8').write(json.dumps(out,ensure_ascii=False,indent=2))
