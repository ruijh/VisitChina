# -*- coding: utf-8 -*-
import requests, json
S = requests.Session(); S.headers.update({'User-Agent':'Guangdong20StopOfflineMap/1.0 (coordinate research)'})
queries = [
 ('zh','广州塔'),('zh','陈家祠'),('zh','丹霞山'),('zh','南华寺'),('zh','开平碉楼与村落'),('zh','七星岩 (肇庆)'),('zh','鼎湖山'),('zh','惠州西湖'),('zh','罗浮山'),('zh','广济桥 (潮州)'),('zh','南澳岛'),('zh','珠海渔女'),('zh','大鹏所城'),('zh','佛山祖庙'),('zh','连州地下河'),('zh','梅关古道'),('zh','万绿湖'),('zh','泰安楼'),('zh','湖光岩'),('zh','孙中山故居'),
 ('en','Canton Tower'),('en','Chen Clan Ancestral Hall'),('en','Mount Danxia'),('en','Nanhua Temple'),('en','Kaiping Diaolou'),('en','Seven Star Crags'),('en','Dinghu Mountain'),('en','Huizhou West Lake'),('en','Mount Luofu'),('en','Guangji Bridge'),('en','Nan\'ao Island'),('en','Zhuhai Fisher Girl'),('en','Dapeng Fortress'),('en','Foshan Ancestral Temple'),('en','Lianzhou Underground River'),('en','Meiguan Pass'),('en','Wanlv Lake'),('en','Tai\'an Lou'),('en','Huguangyan'),('en','Former Residence of Sun Yat-sen (Zhongshan)')]
out=[]
for lang,t in queries:
    try:
        r=S.get('https://%s.wikipedia.org/w/api.php'%lang,params={'action':'query','format':'json','prop':'coordinates|pageimages','piprop':'original|name','titles':t,'redirects':1,'colimit':'max'},timeout=25)
        j=r.json(); pages=j.get('query',{}).get('pages',{}); pg=next(iter(pages.values()))
        coords=pg.get('coordinates'); title=pg.get('title'); missing='missing' in pg
        out.append({'lang':lang,'query':t,'title':title,'missing':missing,'coords':coords,'pageimage':pg.get('pageimage'),'orig':pg.get('original',{}).get('source') if pg.get('original') else None})
        print(lang,t,'=>',title, coords, flush=True)
    except Exception as e:
        out.append({'lang':lang,'query':t,'error':repr(e)}); print('ERR',lang,t,e, flush=True)
open(r'E:\3D地图\guangdong-guide\research\wikipedia-coords-raw.json','w',encoding='utf-8').write(json.dumps(out,ensure_ascii=False,indent=2))
