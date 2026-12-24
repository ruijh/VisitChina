import json,time,urllib.parse,urllib.request,urllib.error,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]
st=json.loads((R/'data/stations.json').read_text('utf-8'))['stations']
urls=[]
for s in st:
  for u in s['sources']:
    if u not in urls: urls.append(u)
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36','Accept-Language':'zh-CN,zh;q=0.9'}
pf=R/'research/link-check.json'
res=json.loads(pf.read_text('utf-8')) if pf.exists() else {}
def save(): pf.write_text(json.dumps(res,ensure_ascii=False,indent=1),'utf-8')
def check(u):
  if 'wikipedia.org' in u:
    t=urllib.parse.unquote(u.split('/wiki/',1)[1])
    api='https://zh.wikipedia.org/w/api.php?action=query&format=json&titles='+urllib.parse.quote(t)
    for a in range(2):
      try:
        req=urllib.request.Request(api,headers=UA)
        with urllib.request.urlopen(req,timeout=20) as r: j=json.loads(r.read().decode('utf-8'))
        pages=j['query']['pages']; missing=any('missing' in v for v in pages.values()); return ('MISSING' if missing else 'EXISTS')
      except Exception as ex:
        err=repr(ex)[:50]
        if '429' in err: time.sleep(8)
        else: time.sleep(1)
    return 'ERR:'+err
  try:
    req=urllib.request.Request(u,headers=UA)
    with urllib.request.urlopen(req,timeout=9) as r: return str(r.status)
  except urllib.error.HTTPError as ex: return str(ex.code)
  except Exception as ex: return 'ERR:'+repr(ex)[:40]
for u in urls:
  if u in res and (res[u].startswith('200') or res[u]=='EXISTS'): continue
  res[u]=check(u); save(); print(u[:70],'->',res[u],flush=True)
  time.sleep(0.5 if 'wikipedia' not in u else 1.2)
print('DONE OK',sum(1 for v in res.values() if v in ('200','EXISTS')),'/',len(urls),flush=True)
print('BAD',[(u,v) for u,v in res.items() if v not in ('200','EXISTS')],flush=True)