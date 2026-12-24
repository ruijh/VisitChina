# -*- coding: utf-8 -*-
"""Fetch zh.wikipedia coordinates + intro extracts (verifiable source records) for planned stations and alternatives."""
import os, json, time, sys, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'wiki'); os.makedirs(OUT, exist_ok=True)
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (independent facts research)'})
TITLES = ['\u9f99\u95e8\u77f3\u7a9f','\u5c11\u6797\u5bfa','\u8001\u541b\u5c71','\u4e91\u53f0\u5c71','\u6bb7\u589f','\u767d\u9a6c\u5bfa','\u6cb3\u5357\u535a\u7269\u9662','\u6e05\u660e\u4e0a\u6cb3\u56ed','\u5f00\u5c01\u5e9c','\u5927\u76f8\u56fd\u5bfa','\u592a\u884c\u5927\u5ce1\u8c37','\u7ea2\u65d7\u6e20','\u9f99\u6f6d\u5927\u5ce1\u8c37','\u5c27\u5c71','\u795e\u519c\u5c71','\u8292\u7800\u5c71','\u5d56\u5c48\u5c71','\u9e21\u516c\u5c71','\u738b\u5c4b\u5c71','\u51fd\u8c37\u5173',
         '\u5173\u6797','\u4e2d\u5cb3\u5e99','\u5d69\u9633\u4e66\u9662','\u5d69\u5cb3\u5bfa\u5854','\u767b\u5c01\u89c2\u661f\u53f0','\u4e8c\u91cc\u5934\u590f\u90fd\u9057\u5740\u535a\u7269\u9986','\u5e94\u5929\u95e8','\u5f00\u5c01\u94c1\u5854','\u9f99\u4ead','\u4e2d\u539f\u5927\u4f5b','\u90ed\u4eae\u6751','\u4e07\u4ed9\u5c71','\u516b\u91cc\u6c9f','\u767d\u4e91\u5c71','\u5357\u6e7e\u6e56','\u8346\u7d2b\u5173','\u5185\u4e61\u53bf\u8859','\u5357\u9633\u6b66\u4faf\u7960','\u5c71\u9655\u7518\u4f1a\u9986','\u592a\u660a\u9675','\u6bd4\u5e72\u5e99','\u90d1\u5dde\u4e8c\u4e03\u7eaa\u5ff5\u5854','\u6d1b\u9633\u535a\u7269\u9986','\u66f9\u64cd\u9ad8\u9675','\u5b8b\u9675']
def get(base, params, tries=4):
    for i in range(tries):
        try:
            r = S.get(base, params=params, timeout=40)
            if r.status_code == 200: return r.json()
            if r.status_code == 404: return None
        except Exception as e:
            pass
        time.sleep(1.5*(i+1))
    return None
res = {}
for t in TITLES:
    j = get('https://zh.wikipedia.org/w/api.php', {'action':'query','prop':'coordinates|extracts','explaintext':'1','exintro':'1','redirects':'1','titles':t,'format':'json','formatversion':'2','colimit':'max'})
    page = None
    if j and j.get('query',{}).get('pages'):
        p = j['query']['pages'][0]
        if p.get('missing') or not p.get('coordinates'):
            sr = get('https://zh.wikipedia.org/w/api.php', {'action':'query','list':'search','srsearch':t,'srlimit':'1','format':'json','formatversion':'2'})
            hits = (sr or {}).get('query',{}).get('search',[])
            if hits:
                j2 = get('https://zh.wikipedia.org/w/api.php', {'action':'query','prop':'coordinates|extracts','explaintext':'1','exintro':'1','redirects':'1','titles':hits[0]['title'],'format':'json','formatversion':'2','colimit':'max'})
                if j2 and j2.get('query',{}).get('pages'): p = j2['query']['pages'][0]
    else:
        p = None
    if p and not p.get('missing'):
        co = (p.get('coordinates') or [{}])[0]
        res[t] = {'title': p.get('title'), 'pageid': p.get('pageid'), 'lon': co.get('lon'), 'lat': co.get('lat'), 'coordSource': 'zh.wikipedia API prop=coordinates', 'extract': (p.get('extract') or '')[:900], 'url': 'https://zh.wikipedia.org/?curid=%s' % p.get('pageid'), 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
        json.dump(p, open(os.path.join(OUT, 'zh_%s.json' % p.get('pageid')), 'w', encoding='utf-8'), ensure_ascii=False)
        print('OK  %s -> %s | %.4f, %.4f | %s' % (t.encode('unicode_escape').decode()[:30], (p.get('title') or '').encode('unicode_escape').decode()[:40], co.get('lon') or 0, co.get('lat') or 0, (p.get('extract') or '')[:60].encode('unicode_escape').decode()))
    else:
        res[t] = None; print('MISS', t.encode('unicode_escape').decode())
    time.sleep(0.5)
json.dump(res, open(os.path.join(OUT, '_coords-summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SAVED', len([k for k, v in res.items() if v]), '/', len(TITLES))
