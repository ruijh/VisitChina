import os,json,time,urllib.request,urllib.parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); UA='guizhou-guide-research/1.0 (geographic compilation)'
NAMES={'黄果树瀑布':'黄果树瀑布','龙宫':'龙宫 安顺 溶洞','青岩古镇':'青岩古镇','天河潭':'天河潭','遵义会议会址':'遵义会议会址','娄山关':'娄山关','赤水大瀑布':'赤水大瀑布','乌蒙大草原':'乌蒙大草原','织金洞':'织金洞','百里杜鹃':'百里杜鹃','威宁草海':'草海','阿西里西·大韭菜坪':'韭菜坪','梵净山':'梵净山','西江千户苗寨':'西江千户苗寨','镇远古城':'镇远古城','肇兴侗寨':'肇兴侗寨','加榜梯田':'加榜梯田','荔波小七孔':'小七孔','万峰林':'万峰林','马岭河峡谷':'马岭河峡谷'}
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':UA});
    for a in range(3):
        try:
            with urllib.request.urlopen(req,timeout=25) as r: return json.loads(r.read().decode('utf-8'))
        except Exception as e: last=e; time.sleep(1.2*(a+1))
    raise last
out={}
for k,q in NAMES.items():
    try:
        d=get('https://www.wikidata.org/w/api.php?'+urllib.parse.urlencode({'action':'wbsearchentities','search':q,'language':'zh','uselang':'zh','limit':4,'format':'json'}))
        ids=[x['id'] for x in d.get('search',[])]; rec={'search':q,'hits':[{'id':x['id'],'label':x.get('label'),'desc':x.get('description')} for x in d.get('search',[])],'entities':{}}
        if ids:
            d2=get('https://www.wikidata.org/w/api.php?'+urllib.parse.urlencode({'action':'wbgetentities','ids':'|'.join(ids),'props':'claims|labels','languages':'zh|en','format':'json'}))
            for eid,e in d2.get('entities',{}).items():
                cl=e.get('claims',{}); p625=cl.get('P625',[]); p17=cl.get('P17',[]); p131=cl.get('P131',[])
                co=None
                if p625:
                    v=p625[0]['mainsnak'].get('datavalue',{}).get('value',{}); co=[v.get('latitude'),v.get('longitude')] if v else None
                rec['entities'][eid]={'label':(e.get('labels',{}).get('zh') or e.get('labels',{}).get('en') or {}).get('value'),'coord':co,'country':[x['mainsnak'].get('datavalue',{}).get('value',{}).get('id') for x in p17],'admin':[x['mainsnak'].get('datavalue',{}).get('value',{}).get('id') for x in p131]}
        out[k]=rec; print(k,[(x['id'],x.get('label'),x.get('desc')) for x in rec['hits'][:2]])
    except Exception as e: out[k]={'error':str(e)}; print(k,'ERR',e)
    time.sleep(0.25)
json.dump(out,open(os.path.join(ROOT,'research','coords_wikidata.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
