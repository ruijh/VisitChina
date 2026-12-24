import requests,time
UA={'User-Agent':'shaanxi-guide-research/1.0 (offline travel map build)'}
for u in ['https://tiles.openfreemap.org/planet/20261220_080001_pt/10/821/407.pbf','https://tiles.openfreemap.org/planet/10/821/407.pbf']:
    t=time.time()
    try:
        r=requests.get(u,headers=UA,timeout=25); print(r.status_code,len(r.content),r.headers.get('content-type'),round(time.time()-t,1),'s',u[-50:])
    except Exception as e: print('ERR',repr(e)[:150],round(time.time()-t,1),'s',u[-50:])
