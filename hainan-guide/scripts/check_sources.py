# -*- coding: utf-8 -*-
"""Verify every station source URL resolves (records HTTP status; some gov portals may block bots - recorded honestly)."""
import os, json, urllib.request, urllib.parse, concurrent.futures as cf, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
j = json.load(open(os.path.join(ROOT, 'data', 'attractions.json'), encoding='utf-8'))
urls = sorted({u for s in j['stations'] for u in s['sources']})
def probe(u):
    pu = urllib.parse.urlsplit(u)
    safe = urllib.parse.urlunsplit((pu.scheme, pu.netloc, urllib.parse.quote(urllib.parse.unquote(pu.path)), pu.query, ''))
    for method in ('GET',):
        try:
            req = urllib.request.Request(safe, method=method, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) HainanTravelMapResearch/1.0', 'Accept-Language': 'zh-CN,zh;q=0.9'})
            with urllib.request.urlopen(req, timeout=15) as r:
                r.read(2048); return {'url': u, 'status': r.status, 'ok': 200 <= r.status < 400, 'finalHost': urllib.parse.urlsplit(r.geturl()).netloc}
        except urllib.error.HTTPError as e:
            return {'url': u, 'status': e.code, 'ok': False, 'error': 'HTTPError'}
        except Exception as e:
            return {'url': u, 'status': None, 'ok': False, 'error': str(e)[:100]}
res = []
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    res = list(ex.map(probe, urls))
out = {'checkedAt': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'total': len(res), 'ok': sum(1 for r in res if r['ok']), 'results': res}
json.dump(out, open(os.path.join(ROOT, 'research', 'sources_check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for r in res: print(r['status'], r['url'][:88], r.get('error', ''))
print('TOTAL', out['total'], 'OK', out['ok'])
