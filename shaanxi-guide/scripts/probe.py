import json,sys,requests,os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36'}
for name,url,out in [('datav','https://geo.datav.aliyun.com/areas_v3/bound/610000_full.json','data/raw_boundary_probe.json'),('ofm','https://tiles.openfreemap.org/planet','data/raw_ofm_planet.json'),('mapzen','https://s3.amazonaws.com/elevation-tiles-prod/terrarium/10/824/382.png','data/dem_probe.png')]:
    try:
        r=requests.get(url,headers=UA,timeout=40)
        print(name,r.status_code,len(r.content),r.headers.get('content-type'))
        if r.status_code==200: open(os.path.join(BASE,out),'wb').write(r.content)
    except Exception as e: print(name,'ERR',repr(e)[:200])
