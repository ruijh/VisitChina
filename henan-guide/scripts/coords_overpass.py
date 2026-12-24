# -*- coding: utf-8 -*-
import os, json, re, time, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'overpass'); os.makedirs(OUT, exist_ok=True)
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (one-off geographic research)'})
names = ['\u4e91\u53f0\u5c71','\u9f99\u6f6d\u5927\u5ce1\u8c37','\u9f99\u6f6d\u5ce1','\u795e\u519c\u5c71','\u5357\u9633\u6b66\u4faf\u7960','\u5357\u6e7e\u6e56','\u516b\u91cc\u6c9f','\u767d\u4e91\u5c71','\u4e07\u4ed9\u5c71','\u738b\u5c4b\u5c71','\u7ea2\u65d7\u6e20','\u5173\u6797','\u9f99\u4ead','\u5d69\u9633\u4e66\u9662','\u7985\u5b97\u5bfa','\u795e\u57ad\u5c71','\u5c27\u5c71']
rx = '|'.join(names)
q = '[out:json][timeout:60];(nwr["name"~"%s"](31.0,110.0,36.8,117.0););out center tags 300;' % rx
res = None
for i in range(3):
    try:
        r = S.post('https://overpass-api.de/api/interpreter', data={'data': q}, timeout=90)
        print('overpass status', r.status_code, len(r.content))
        if r.status_code == 200: res = r.json(); break
    except Exception as e:
        print('ERR', type(e).__name__, str(e)[:80])
    time.sleep(5)
if res:
    json.dump(res, open(os.path.join(OUT, 'named_areas.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    els = res.get('elements', [])
    print('elements', len(els))
    for e in els:
        t = e.get('tags', {}); lat = e.get('lat') or (e.get('center') or {}).get('lat'); lon = e.get('lon') or (e.get('center') or {}).get('lon')
        kinds = ' '.join('%s=%s' % (k, t[k]) for k in ('tourism','natural','leisure','historic','amenity','place','boundary','water','waterway','highway','man_made') if k in t)
        if lat is None: continue
        print('%9.5f %9.5f  %-18s %-10s %s' % (lon, lat, (t.get('name') or '')[:18].encode('unicode_escape').decode()[:30], e['type'], kinds[:70].encode('unicode_escape').decode()))
else:
    print('OVERPASS FAILED')
