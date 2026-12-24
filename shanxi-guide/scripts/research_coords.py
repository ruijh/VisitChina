# -*- coding: utf-8 -*-
"""Resumable Shanxi coordinates from Overpass named building/geometry evidence."""
from pathlib import Path
import json, time, urllib.parse, urllib.request
from research_sources import get
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'research'
QUERIES=[('shanxi_01','日昇昌旧址'),('shanxi_02','云冈石窟'),('shanxi_03','显通寺'),('shanxi_04','佛宫寺'),('shanxi_05','悬空寺'),('shanxi_06','圣母殿'),('shanxi_07','乔家大院'),('shanxi_08','王家大院'),('shanxi_09','雁门关'),('shanxi_10','壶口瀑布'),('shanxi_11','大槐树'),('shanxi_12','关帝庙'),('shanxi_13','永乐宫'),('shanxi_14','普救寺'),('shanxi_15','皇城相府'),('shanxi_16','八泉峡'),('shanxi_17','绵山'),('shanxi_18','恒山'),('shanxi_19','佛光寺'),('shanxi_20','南禅寺')]
rows=[]
url='https://overpass.kumi.systems/api/interpreter'
cache=OUT/'osm_raw';cache.mkdir(parents=True,exist_ok=True)
for i,(sid,name) in enumerate(QUERIES):
    if sid=='shanxi_12':
        selector=nwr if False else '[place_name][place_name="Shanxi"]' # replaced below with bbox
        query='[out:json][timeout:100];nwr["name"~"^(解州关帝庙|关帝庙)$"](34.75,110.85,35.05,110.99);out center tags;'
    elif sid=='shanxi_18':
        query='[out:json][timeout:100];nwr["name"~"(恒山|北岳)"](39.5,113.3,40.0,114.0);out center tags;'
    elif sid=='shanxi_20':
        query='[out:json][timeout:100];nwr["name"="南禅寺"](38.55,112.65,39.0,113.25);out center tags;'
    else:
        query='[out:json][timeout:100];area["ISO3166-1"="CN"]->.a;nwr["name"~"'+name+'"](34.2,109.9,40.85,114.8);out center tags;'
    raw=None
    for attempt in range(3):
        try:
            raw=get(url+'?'+urllib.parse.urlencode({'data':query}),2)
            json.loads(raw);break
        except Exception as e:
            print(sid,'attempt',attempt,repr(e),flush=True);raw=None;time.sleep(5)
    if raw:
        (cache/f'{sid}.json').write_bytes(raw)
    data=json.loads(raw) if raw else {}
    items=[]
    for el in data.get('elements',[]):
        tags=el.get('tags',{}); center=el.get('center',{})
        lat=el.get('lat',center.get('lat'));lon=el.get('lon',center.get('lon'))
        items.append({'type':el['type'],'id':el['id'],'name':tags.get('name'),'name_en':tags.get('name:en'),'lat':lat,'lng':lon,'url':'https://www.openstreetmap.org/'+el['type']+'/'+str(el['id']),'tags':{k:v for k,v in tags.items() if k in ['name','name:en','tourism','historic','building','amenity','natural','man_made','wikidata','wikipedia','start_date','heritage','description']}})
    rows.append({'id':sid,'query':name,'response_file':str((cache/f'{sid}.json').relative_to(ROOT)) if raw else None,'candidates':items})
    print(sid,len(items),flush=True)
    for c in items[:8]: print(' ',c['type'],c['id'],c['name'],c['lat'],c['lng'],flush=True)
    (OUT/'coord_candidates.json').write_text(json.dumps({'datum':'WGS84','items':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    time.sleep(2)
