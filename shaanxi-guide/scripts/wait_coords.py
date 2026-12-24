import json,time,os
p=r'E:\3D地图\shaanxi-guide\research\raw\coords-cache.json'
t0=time.time()
while time.time()-t0<200:
    try:
        c=json.load(open(p,encoding='utf-8'))
        if len(c)>=20: break
    except Exception: pass
    time.sleep(3)
c=json.load(open(p,encoding='utf-8')); print('stations',len(c))
def f(w):
    co=(w.get('coords') or [{}])[0]
    return ('%.5f,%.5f'%(co['lat'],co['lon'])) if co.get('lat') is not None else ('ERR:'+w.get('error','?'))
for sid,e in c.items():
    zh=e['zh'][-1] if e['zh'] else {}; en=e['en'][-1] if e['en'] else {}
    n=e['nominatim'][0]['results'] if e['nominatim'] else []
    print(sid,'| zh',f(zh),'| en',f(en),'| osm',[(round(float(x['lat']),5),round(float(x['lon']),5),x['type'],(x['name'] or '')[:14]) for x in n[:2]])
