import json, urllib.request, urllib.parse
UA='HainanTravelMapResearch/1.0 (local research; single-file travel map)'
def api(host,p):
    p=dict(p); p['format']='json'
    try:
        with urllib.request.urlopen(urllib.request.Request('https://%s/w/api.php?%s'%(host,urllib.parse.urlencode(p)),headers={'User-Agent':UA}),timeout=25) as r: return json.loads(r.read().decode())
    except Exception as e: return {'error':str(e)[:90]}
j=api('commons.wikimedia.org',{'action':'query','list':'categorymembers','cmtitle':'Category:Zhongshan Road, Haikou','cmtype':'file|subcat','cmlimit':'50'})
print('ZS members', len((j.get('query') or {}).get('categorymembers') or []), str(j.get('error',''))[:80], [x['title'][:40] for x in ((j.get('query') or {}).get('categorymembers') or [])[:4]])
j=api('commons.wikimedia.org',{'action':'query','list':'categorymembers','cmtitle':'Category:Haikou','cmtype':'subcat','cmlimit':'500'})
ms=[x['title'][9:] for x in ((j.get('query') or {}).get('categorymembers') or [])]
print('HK subcats', len(ms), str(j.get('error',''))[:60], [x for x in ms if any(k in x.lower() for k in ['qilou','road','street','old','arcade'])][:20])
j=api('www.wikidata.org',{'action':'wbsearchentities','search':'海口骑楼老街','language':'zh','limit':'5'})
print('WD', [(x['id'], x.get('label'), (x.get('description') or '')[:30]) for x in (j.get('search') or [])], str(j.get('error',''))[:60])
