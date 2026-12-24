# -*- coding: utf-8 -*-
import os, json, time, urllib.request, urllib.parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,'research','nominatim')
UA='YunnanGuideResearch/1.0 (local educational travel map; contact none)'
Q={'lugu_daluoshui2':'大落水 宁蒗','lugu_lige2':'里格村 宁蒗','lugu_scenic':'泸沽湖景区 云南','lugu_yongning':'永宁镇 宁蒗 泸沽湖'}
for k,q in Q.items():
    fp=os.path.join(OUT,k+'.json')
    if os.path.exists(fp) and os.path.getsize(fp)>2: res=json.load(open(fp,encoding='utf-8'))['results']
    else:
        url='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode({'q':q,'format':'jsonv2','limit':5,'countrycodes':'cn','accept-language':'zh-CN','addressdetails':1})
        try:
            req=urllib.request.Request(url,headers={'User-Agent':UA})
            with urllib.request.urlopen(req,timeout=30) as r: res=json.loads(r.read().decode('utf-8'))
            json.dump({'query':q,'url':url,'results':res},open(fp,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
        except Exception as e: print('FAIL',k,e); res=[]
        time.sleep(1.25)
    print(k,[(r.get('lat'),r.get('lon'),r.get('type'),(r.get('display_name') or '')[:75]) for r in res[:4]])
