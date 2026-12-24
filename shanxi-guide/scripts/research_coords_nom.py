# -*- coding: utf-8 -*-
from pathlib import Path
import json,time,urllib.parse
from research_sources import get
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research'
Q=[('shanxi_01','日昇昌旧址,平遥县,山西省,中国'),('shanxi_03','显通寺,五台山,山西省,中国'),('shanxi_04','佛宫寺释迦塔,应县,山西省,中国'),('shanxi_05','悬空寺,浑源县,山西省,中国'),('shanxi_06','圣母殿,晋祠,山西省,中国'),('shanxi_07','乔家大院,祁县,山西省,中国'),('shanxi_08','王家大院,灵石县,山西省,中国'),('shanxi_09','雁门关,代县,山西省,中国'),('shanxi_10','壶口瀑布,吉县,山西省,中国'),('shanxi_11','洪洞大槐树,洪洞县,山西省,中国'),('shanxi_12','解州关帝庙,运城,山西省,中国'),('shanxi_13','永乐宫,芮城县,山西省,中国'),('shanxi_14','普救寺,永济市,山西省,中国'),('shanxi_15','皇城相府,阳城县,山西省,中国'),('shanxi_16','八泉峡,壶关县,山西省,中国'),('shanxi_17','绵山,介休市,山西省,中国'),('shanxi_18','恒山,浑源县,山西省,中国'),('shanxi_19','佛光寺,五台县,山西省,中国'),('shanxi_20','南禅寺,五台县,山西省,中国')]
rows=[]
for sid,q in Q:
    url='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode({'q':q,'format':'jsonv2','limit':6,'addressdetails':1,'extratags':1})
    try:
        d=json.loads(get(url));(OUT/'osm_raw'/f'nom_{sid}.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');rows.append({'id':sid,'query':q,'candidates':[{'name':x.get('name'),'osm_type':x.get('osm_type'),'osm_id':x.get('osm_id'),'lat':float(x['lat']),'lng':float(x['lon']),'type':x.get('type'),'category':x.get('category'),'display_name':x.get('display_name'),'tags':x.get('extratags'),'boundingbox':x.get('boundingbox')} for x in d]})
    except Exception as e:rows.append({'id':sid,'query':q,'error':repr(e),'candidates':[]})
    print(sid,len(rows[-1]['candidates']),flush=True)
    for c in rows[-1]['candidates'][:4]:print(' ',c['name'],c['lat'],c['lng'],c['type'],flush=True)
    (OUT/'coord_candidates.json').write_text(json.dumps({'datum':'WGS84','items':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    time.sleep(1.1)
