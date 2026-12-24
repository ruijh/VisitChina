# -*- coding: utf-8 -*-
import json, time, urllib.request, urllib.parse, sys
UA = 'HainanTravelMapResearch/1.0 (local research; single-file travel map)'
def api(params, host='commons.wikimedia.org'):
    p = dict(params); p['format'] = 'json'
    u = 'https://%s/w/api.php?%s' % (host, urllib.parse.urlencode(p))
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=25) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:
            err = e; time.sleep(2.0 * (k + 1))
    return {'error': str(err)}
qs = sys.argv[1:]
for q in qs:
    j = api({'action':'query','list':'search','srsearch':q,'srnamespace':'6','srlimit':'15'})
    hits = [h['title'] for h in (j.get('query') or {}).get('search', [])]
    print('FILES', q, '->', len(hits)); print('   ' + '\n   '.join(hits[:15]))
    j2 = api({'action':'query','list':'search','srsearch':q,'srnamespace':'14','srlimit':'8'})
    ch = [h['title'] for h in (j2.get('query') or {}).get('search', [])]
    print('CATS', q, '->', ch)
    time.sleep(0.6)
