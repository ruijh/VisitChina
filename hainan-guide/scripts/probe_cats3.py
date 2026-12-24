import json, time, urllib.request, urllib.parse
UA='HainanTravelMapResearch/1.0 (local research; single-file travel map)'
def api(p):
    p=dict(p); p['format']='json'
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p),headers={'User-Agent':UA}),timeout=20) as r: return json.loads(r.read().decode())
        except Exception as e: err=str(e)[:60]; time.sleep(7 if '429' in err else 2)
    return {'error':err}
j=api({'action':'query','list':'categorymembers','cmtitle':'Category:Zhongshan Road, Haikou','cmtype':'file|subcat','cmlimit':'60'})
ms=[(x['title'],x['ns']) for x in ((j.get('query') or {}).get('categorymembers') or [])]
print('ZS_HK members',len(ms),str(j.get('error',''))[:50],ms[:8],flush=True); time.sleep(2)
for pre in ['Boai Road','Jiefang Road','Desheng','Xinhua Road, Haikou','Old Street','Qilou']:
    j=api({'action':'query','list':'allcategories','acprefix':pre,'aclimit':'50'})
    cs=[c['*'] for c in ((j.get('query') or {}).get('allcategories') or []) if 'Haikou' in c['*'] or 'Qilou' in c['*'] or 'Hainan' in c['*']]
    print('PRE',pre,cs[:10],str(j.get('error',''))[:40],flush=True); time.sleep(1.6)
