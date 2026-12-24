# -*- coding: utf-8 -*-
import json, urllib.request, urllib.error, concurrent.futures as cf, ssl, os, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name=sys.argv[1] if len(sys.argv)>1 else 'candidate_urls.json'
URLS=json.load(open(os.path.join(ROOT,'scripts',name),encoding='utf-8'))
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def one(u):
    try:
        req=urllib.request.Request(u,headers={'User-Agent':UA,'Accept-Language':'zh-CN,zh;q=0.9'})
        with urllib.request.urlopen(req,timeout=18,context=ctx) as r:
            b=r.read(4096); return {'url':u,'status':r.status,'finalUrl':r.geturl(),'bytesRead':len(b)}
    except urllib.error.HTTPError as e: return {'url':u,'status':e.code,'error':'HTTPError'}
    except Exception as e: return {'url':u,'status':None,'error':str(e)[:90]}
res=[]
with cf.ThreadPoolExecutor(max_workers=10) as ex:
    for r in ex.map(one,URLS): res.append(r)
out=os.path.join(ROOT,'research',name.replace('.json','_check.json'))
json.dump({'checkedAt':'2026-12-24','results':res},open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
for r in res:
    if r.get('status')!=200: print('BAD',r.get('status'),r['url'],r.get('error',''))
print('checked',len(res),'ok200',sum(1 for r in res if r.get('status')==200),'bad',sum(1 for r in res if r.get('status')!=200))
