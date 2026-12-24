# -*- coding: utf-8 -*-
import os, json, time, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(ROOT, 'photos', 'candidates', 'longmen-shiku.json'), encoding='utf-8'))
c = d['candidates'][0]
print('TITLE', c['title'].encode('unicode_escape').decode())
print('URL', c['url']); print('THUMB', (c['thumburl'] or '')[:160]); print('DESC', c['descriptionurl'])
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (independent photo audit; low rate)'})
for label, u in [('thumb', c['thumburl']), ('orig-head', c['url'])]:
    t0 = time.time()
    try:
        r = S.get(u, timeout=30, stream=True)
        cl = r.headers.get('content-length'); ct = r.headers.get('content-type')
        if label == 'orig-head':
            r.close()
            print(label, r.status_code, ct, cl, round(time.time()-t0,1), 's')
        else:
            b = r.content
            print(label, r.status_code, ct, cl, 'got', len(b), 'magic', b[:3], round(time.time()-t0,1), 's')
    except Exception as e:
        print(label, 'ERR', type(e).__name__, str(e)[:80])
    time.sleep(1.5)
