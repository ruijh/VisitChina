import json, time, urllib.request, urllib.parse
UA='HainanTravelMapResearch/1.0 (local research; single-file travel map)'
def api(host,p):
    p=dict(p); p['format']='json'
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request('https://%s/w/api.php?%s'%(host,urllib.parse.urlencode(p)),headers={'User-Agent':UA}),timeout=20) as r: return json.loads(r.read().decode())
        except Exception as e: err=str(e)[:70]; time.sleep(6 if '429' in err else 2)
    return {'error':err}
for pre in ['Binglang','Dongzhai','Wuzhi','Dongpo','Tonggu','Nanwan','Qilou','Qixian','MaAnling','Haikou']:
    j=api('commons.wikimedia.org',{'action':'query','list':'allcategories','acprefix':pre,'aclimit':'200'})
    cs=[c['*'] for c in ((j.get('query') or {}).get('allcategories') or [])]
    if pre=='Haikou': cs=[c for c in cs if any(k in c.lower() for k in ['qilou','road','street','old','arcade'])]
    print('PRE',pre,len(cs),cs[:12], str(j.get('error',''))[:40], flush=True); time.sleep(1.2)
