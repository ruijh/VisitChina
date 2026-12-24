# -*- coding: utf-8 -*-
import os, json, time, urllib.request, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RES = os.path.join(ROOT, 'research')
UA = 'HainanTravelMapResearch/1.0 (independent local research)'
def get(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=30) as r: return json.loads(r.read().decode('utf-8'))
        except Exception as e: time.sleep(1.5); last = e
    return {'error': str(last)}
Q = [('fenjiezhou_a','分界洲', None), ('fenjiezhou_b','Fenjiezhou Island', 'Hainan'),
     ('dongzhaigang_a','东寨港', 'Hainan'), ('dongzhaigang_b','东寨港红树林', 'Hainan'),
     ('dongjiao_a','东郊椰林', 'Hainan'), ('dongjiao_b','东郊镇', '文昌'),
     ('yudaitan_a','玉带滩', '琼海'), ('wuzhishan_a','五指山', '海南'), ('wuzhishan_b','五指山国家级自然保护区', '海南'),
     ('shihua_a','石花水洞', '海南'), ('shihua_b','石花水洞地质公园', '儋州')]
out = {}
for key, q, extra in Q:
    params = {'q': (q + ' ' + extra) if extra else q, 'format': 'jsonv2', 'limit': 4, 'accept-language': 'zh-CN'}
    if extra is None: params['countrycodes'] = 'cn'
    u = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(params)
    res = get(u); res = res if isinstance(res, list) else []
    out[key] = {'url': u, 'results': res}
    for r in res[:3]:
        print('%-14s %-42s %9s,%10s %s/%s' % (key, (r.get('display_name') or '')[:42], r.get('lat'), r.get('lon'), r.get('category'), r.get('type')))
    time.sleep(1.1)
json.dump(out, open(os.path.join(RES, 'nominatim', '_extra.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
