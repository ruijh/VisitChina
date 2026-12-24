# -*- coding: utf-8 -*-
"""Overpass lookups for stations whose Nominatim hit was weak/off. Saves raw to research/raw/overpass.json"""
import os, json, time, requests
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'research', 'raw')
UA = {'User-Agent': 'shaanxi-guide-research/1.0 (offline travel-map study)'}
Q = {
 'terracotta': '兵马俑|一号坑|秦始皇帝陵',
 'daming': '含元殿|丹凤门|大明宫',
 'weiyang': '未央宫|前殿',
 'huashan': '华山|南峰|玉泉院|西岳庙',
 'qianling': '乾陵',
 'maoling': '茂陵|霍去病墓',
 'huangdi': '黄帝陵|轩辕庙',
 'hukou': '壶口瀑布',
 'baota': '宝塔山|岭山寺塔|延安宝塔',
 'yangjialing': '杨家岭',
 'qingmuchuan': '青木川',
 'zhenbeitai': '镇北台',
 'jinsi': '金丝峡|金丝大峡谷',
}
BBOX = '31.6,105.4,39.7,111.3'  # S,W,N,E
OUT = os.path.join(RAW, 'overpass.json')
res = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
for key, rx in Q.items():
    if key in res and res[key].get('elements') is not None: continue
    q = '[out:json][timeout:40];(nwr["name"~"%s"](%s););out center tags;' % (rx, BBOX)
    got = None
    for i in range(3):
        try:
            r = requests.post('https://overpass-api.de/api/interpreter', data={'data': q}, headers=UA, timeout=55)
            if r.status_code == 200: got = r.json(); break
            print(' ', key, 'http', r.status_code, flush=True)
        except Exception as e: print(' ', key, 'err', repr(e)[:80], flush=True)
        time.sleep(3 * (i + 1))
    res[key] = got or {'elements': None}
    json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    els = (got or {}).get('elements', []) or []
    slim = []
    for e in els[:14]:
        lat = e.get('lat') or (e.get('center') or {}).get('lat'); lon = e.get('lon') or (e.get('center') or {}).get('lon')
        t = e.get('tags', {}); slim.append('%s:%s %s %s %s' % (e.get('type'), e.get('id'), t.get('name'), t.get('tourism') or t.get('historic') or t.get('natural') or t.get('leisure') or t.get('amenity') or t.get('place') or '', ('%.5f,%.5f' % (lat, lon)) if lat else '-'))
    print(key, 'n', len(els), '|', ' ; '.join(slim)[:330], flush=True)
    time.sleep(1.2)
print('OVERPASS DONE', list(k for k,v in res.items() if v.get('elements') is not None))
