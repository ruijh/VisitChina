import json, time, urllib.request, urllib.parse
UA='HainanTravelMapResearch/1.0 (local research; single-file travel map)'
def api(host,p):
    p=dict(p); p['format']='json'
    try:
        with urllib.request.urlopen(urllib.request.Request('https://%s/w/api.php?%s'%(host,urllib.parse.urlencode(p)),headers={'User-Agent':UA}),timeout=20) as r: return json.loads(r.read().decode())
    except Exception as e: return {'error':str(e)[:80]}
for lang,t in [('zh','海口市'),('en','Haikou')]:
    j=api(lang+'.wikipedia.org',{'action':'query','titles':t,'prop':'images','imlimit':'200','redirects':'1'})
    imgs=[i['title'][5:] for p in ((j.get('query') or {}).get('pages') or {}).values() for i in p.get('images',[])]
    keys=['骑楼','老街','中山','博爱','得胜沙','Qilou','Zhongshan','Boai','Jiefang','Xinhua','Desheng']
    hit=[x for x in imgs if any(k in x for k in keys)]
    print(lang,t,'total',len(imgs),'hit',len(hit),hit[:15])
for pre in ['Qilou','Haikou','Zhongshan Road','Boai']:
    j=api('commons.wikimedia.org',{'action':'query','list':'allcategories','acprefix':pre,'aclimit':'25'})
    print('PRE',pre,[c['*'] for c in ((j.get('query') or {}).get('allcategories') or [])])
