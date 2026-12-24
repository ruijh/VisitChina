# -*- coding: utf-8 -*-
import json, time, requests
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (photo audit)'})
API='https://commons.wikimedia.org/w/api.php'
def api(params, tries=6):
    for i in range(tries):
        r = S.get(API, params={'format':'json','formatversion':'2',**params}, timeout=40)
        if r.status_code == 200: return r.json()
        print('  status', r.status_code, 'retry'); time.sleep(10*(i+1))
    return None
for q in ['\u6cb3\u5357\u535a\u7269\u9662', 'Henan Museum', 'Henan Provincial Museum', 'Henan Museum building', '\u6cb3\u5357\u535a\u7269\u9662 \u4e3b\u5c55\u9986']:
    j = api({'action':'query','generator':'search','gsrsearch':q,'gsrnamespace':'6','gsrlimit':'20','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1200'})
    pages = (j or {}).get('query',{}).get('pages',[]) if j else []
    print('Q', q.encode('unicode_escape').decode(), '->', len(pages))
    for p in pages[:14]:
        ii = (p.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
        print('   ', p['title'][:90].encode('unicode_escape').decode(), '|', ii.get('mime'), ii.get('width'), 'x', ii.get('height'), '|', (em.get('LicenseShortName') or {}).get('value'))
    time.sleep(4)
# zh.wikipedia REST summary
for title in ['\u6cb3\u5357\u535a\u7269\u9662']:
    r = S.get('https://zh.wikipedia.org/api/rest_v1/page/summary/' + requests.utils.quote(title), timeout=40)
    j = r.json(); print('WIKI', r.status_code, 'orig', j.get('originalimage'), 'thumb', (j.get('thumbnail') or {}).get('source'))
