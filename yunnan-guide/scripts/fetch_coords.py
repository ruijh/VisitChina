# -*- coding: utf-8 -*-
"""Query Nominatim (OSM) for candidate Yunnan stations, save raw responses."""
import os, sys, json, time, urllib.request, urllib.parse, urllib.error
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,'research','nominatim'); os.makedirs(OUT,exist_ok=True)
UA='YunnanGuideResearch/1.0 (local educational travel map; contact none)'
Q=json.load(open(os.path.join(ROOT,'scripts','nominatim_queries.json'),encoding='utf-8'))
def get(q):
    url='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode({'q':q,'format':'jsonv2','limit':4,'countrycodes':'cn','accept-language':'zh-CN','addressdetails':1})
    req=urllib.request.Request(url,headers={'User-Agent':UA})
    with urllib.request.urlopen(req,timeout=30) as r: return json.loads(r.read().decode('utf-8')),url
out={}
for k,item in Q.items():
    fp=os.path.join(OUT,k+'.json')
    if os.path.exists(fp) and os.path.getsize(fp)>2:
        res=json.load(open(fp,encoding='utf-8')); via='cache'
    else:
        try:
            res,url=get(item['q']); json.dump({'query':item['q'],'url':url,'results':res},open(fp,'w',encoding='utf-8'),ensure_ascii=False,indent=1); via='download'
        except Exception as e:
            print('FAIL',k,e); res=[]; via='error'
        time.sleep(1.25)
    picks=[]
    for r in res[:3]:
        picks.append((r.get('lat'),r.get('lon'),r.get('type'),r.get('class'),(r.get('display_name') or '')[:70]))
    print(k,via,picks)
