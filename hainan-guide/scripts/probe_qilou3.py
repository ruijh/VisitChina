import json, urllib.request, urllib.parse
UA='HainanTravelMapResearch/1.0 (local research; single-file travel map)'
def api(host,p):
    p=dict(p); p['format']='json'
    try:
        with urllib.request.urlopen(urllib.request.Request('https://%s/w/api.php?%s'%(host,urllib.parse.urlencode(p)),headers={'User-Agent':UA}),timeout=20) as r: return json.loads(r.read().decode())
    except Exception as e: return {'error':str(e)[:80]}
for c in ['Zhongshan Road, Haikou','Haikou']:
    j=api('commons.wikimedia.org',{'action':'query','list':'categorymembers','cmtitle':'Category:'+c,'cmtype':'subcat','cmlimit':'500'})
    ms=[x['title'][9:] for x in ((j.get('query') or {}).get('categorymembers') or [])]
    hit=[x for x in ms if any(k in x.lower() for k in ['qilou','road','street','boai','jiefang','old'])]
    print(c,'subcats',len(ms),'hit',len(hit),hit[:25])
