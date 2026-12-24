import os,json,time,urllib.request,urllib.parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); UA='guizhou-guide-research/1.0 (academic geographic compilation)'
NAMES=['黄果树瀑布','龙宫 安顺','青岩古镇','天河潭','遵义会议会址','娄山关','赤水大瀑布','乌蒙大草原','织金洞','百里杜鹃','威宁草海','韭菜坪','梵净山','西江千户苗寨','镇远古城','肇兴侗寨','加榜梯田','荔波小七孔','万峰林','马岭河峡谷']
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':UA}); 
    for a in range(3):
        try:
            with urllib.request.urlopen(req,timeout=25) as r: return json.loads(r.read().decode('utf-8'))
        except Exception as e: last=e; time.sleep(1+a)
    raise last
out={}
for nm in NAMES:
    q=urllib.parse.urlencode({'action':'query','list':'search','srsearch':nm,'srlimit':3,'format':'json'})
    try: d=get('https://zh.wikipedia.org/w/api.php?'+q)
    except Exception as e: out[nm]={'error':str(e)}; continue
    hits=[h['title'] for h in d.get('query',{}).get('search',[])]; out[nm]={'hits':hits}
    if hits:
        q2=urllib.parse.urlencode({'action':'query','prop':'coordinates|extracts','exintro':1,'explaintext':1,'titles':'|'.join(hits),'redirects':1,'format':'json'})
        try: d2=get('https://zh.wikipedia.org/w/api.php?'+q2)
        except Exception as e: out[nm]['detailError']=str(e); continue
        pages=[]
        for p in d2.get('query',{}).get('pages',{}).values():
            co=p.get('coordinates'); pages.append({'title':p.get('title'),'coords':[co[0]['lat'],co[0]['lon']] if co else None,'extract':(p.get('extract') or '')[:220]})
        out[nm]['pages']=pages
    print(nm,'=>',hits)
json.dump(out,open(os.path.join(ROOT,'research','coords_wikipedia_candidates.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
