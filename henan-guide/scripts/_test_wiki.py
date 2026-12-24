# -*- coding: utf-8 -*-
import requests, time
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (independent facts research; contact local)'})
for u in ['https://zh.wikipedia.org/api/rest_v1/page/summary/%E9%BE%99%E9%97%A8%E7%9F%B3%E7%AA%9F', 'https://en.wikipedia.org/api/rest_v1/page/summary/Longmen_Grottoes', 'https://zh.wikipedia.org/w/api.php?action=query&prop=coordinates&titles=%E4%BA%91%E5%8F%B0%E5%B1%B1&format=json&formatversion=2&redirects=1']:
    t0 = time.time()
    try:
        r = S.get(u, timeout=12)
        print(r.status_code, round(time.time()-t0,1), 's', len(r.content), u[:70])
        if 'summary' in u and r.status_code == 200:
            j = r.json(); print('   ', j.get('title'), j.get('coordinates'), (j.get('extract') or '')[:60].encode('unicode_escape').decode())
    except Exception as e:
        print('ERR', type(e).__name__, str(e)[:70], round(time.time()-t0,1), 's', u[:60])
