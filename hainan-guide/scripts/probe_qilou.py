import json, time, urllib.request, urllib.parse
UA='HainanTravelMapResearch/1.0 (local research; single-file travel map)'
def api(host,p):
    p=dict(p); p['format']='json'
    try:
        with urllib.request.urlopen(urllib.request.Request('https://%s/w/api.php?%s'%(host,urllib.parse.urlencode(p)),headers={'User-Agent':UA}),timeout=20) as r: return json.loads(r.read().decode())
    except Exception as e: return {'error':str(e)[:80]}
for c in ['Haikou Qilou Old Street','Qilou Old Street','Qilou in Haikou','Qilou Haikou','Zhongshan Road, Haikou','Zhongshan Road (Haikou)','Haikou Qilou']:
    j=api('commons.wikimedia.org',{'action':'query','generator':'categorymembers','gcmtitle':'Category:'+c,'gcmtype':'file','gcmlimit':'12','prop':'imageinfo','iiprop':'mime|size'})
    pgs=list(((j.get('query') or {}).get('pages') or {}).values())
    print('CAT',c,len(pgs),[p['title'][5:35] for p in pgs[:3]])
for q in ['海口骑楼老街','骑楼老街 海口','Haikou Qilou Old Street']:
    j=api('zh.wikipedia.org',{'action':'query','list':'search','srsearch':q,'srlimit':'4'})
    print('ZHS',q,[h['title'] for h in ((j.get('query') or {}).get('search') or [])])
