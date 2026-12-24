import json, time, urllib.request, urllib.parse
UA='HainanTravelMapResearch/1.0 (local research; single-file travel map)'
def api(p):
    p=dict(p); p['format']='json'
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(p),headers={'User-Agent':UA}),timeout=20) as r: return json.loads(r.read().decode())
        except Exception as e: err=str(e)[:60]; time.sleep(8 if '429' in err else 2)
    return {'error':err}
for pre in ['Dongpo','Haikou']:
    j=api({'action':'query','list':'allcategories','acprefix':pre,'aclimit':'500'})
    cs=[c['*'] for c in ((j.get('query') or {}).get('allcategories') or [])]
    if pre=='Haikou': cs=[c for c in cs if any(k in c.lower() for k in ['qilou','road','street','old','arcade','zhongshan','boai','jiefang'])]
    print(pre,len(cs),cs[:20],str(j.get('error',''))[:50],flush=True); time.sleep(3)
