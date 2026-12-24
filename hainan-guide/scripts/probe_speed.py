import json, time, urllib.request, urllib.parse
UA='HainanTravelMapResearch/1.0 (local research; single-file travel map)'
def t(label, host, p):
    p=dict(p); p['format']='json'; u='https://%s/w/api.php?%s'%(host,urllib.parse.urlencode(p)); t0=time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=25) as r: j=json.loads(r.read().decode())
        print(label, round(time.time()-t0,1),'s pages',len(((j.get('query') or {}).get('pages') or {})), str(j.get('error',''))[:60], flush=True)
    except Exception as e: print(label, round(time.time()-t0,1),'s FAIL', str(e)[:70], flush=True)
t('cat-wuzhizhou','commons.wikimedia.org',{'action':'query','generator':'categorymembers','gcmtitle':'Category:Wuzhizhou Island','gcmtype':'file','gcmlimit':'20','prop':'imageinfo','iiprop':'mime|size'})
t('cat-fenjie','commons.wikimedia.org',{'action':'query','generator':'categorymembers','gcmtitle':'Category:Fenjiezhou Island','gcmtype':'file','gcmlimit':'20','prop':'imageinfo','iiprop':'mime|size'})
t('wiki-en-wuzhizhou','en.wikipedia.org',{'action':'query','titles':'Wuzhizhou Island','prop':'pageimages|images','piprop':'name','imlimit':'60','redirects':'1'})
t('info','commons.wikimedia.org',{'action':'query','titles':'File:Yanoda.jpg','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
