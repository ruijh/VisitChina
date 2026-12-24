# -*- coding: utf-8 -*-
import os, json, time, urllib.request, urllib.parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,'research','nominatim'); os.makedirs(OUT,exist_ok=True)
UA='YunnanGuideResearch/1.0 (local educational travel map; contact none)'
Q={'xishan_a':'西山龙门 昆明','xishan_b':'昆明西山龙门景区','lugu_daluoshui':'大落水村 泸沽湖','lugu_lige':'里格半岛 泸沽湖','lugu_yunnan':'泸沽湖 宁蒗','tulin_scenic':'元谋土林风景区','tulin_wumao':'物茂土林','yuanyang_duoyishu':'多依树梯田 元阳','yuanyang_bada':'坝达梯田 元阳'}
out={}
for k,q in Q.items():
    fp=os.path.join(OUT,k+'.json')
    if os.path.exists(fp) and os.path.getsize(fp)>2: res=json.load(open(fp,encoding='utf-8'))['results']
    else:
        url='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode({'q':q,'format':'jsonv2','limit':4,'countrycodes':'cn','accept-language':'zh-CN','addressdetails':1})
        try:
            req=urllib.request.Request(url,headers={'User-Agent':UA})
            with urllib.request.urlopen(req,timeout=30) as r: res=json.loads(r.read().decode('utf-8'))
            json.dump({'query':q,'url':url,'results':res},open(fp,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
        except Exception as e: print('FAIL',k,e); res=[]
        time.sleep(1.25)
    print(k,[(r.get('lat'),r.get('lon'),r.get('type'),(r.get('display_name') or '')[:60]) for r in res[:3]])
