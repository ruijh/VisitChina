# -*- coding: utf-8 -*-
import json, time, urllib.request, urllib.parse
UA = 'HainanTravelMapResearch/1.0 (local research; single-file travel map)'
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=30) as r: return json.loads(r.read().decode('utf-8'))
    except Exception as e: return {'error': str(e)[:100]}
def cat(c):
    p = {'action':'query','generator':'categorymembers','gcmtitle':'Category:'+c,'gcmtype':'file','gcmlimit':'10','prop':'imageinfo','iiprop':'url|size|mime','iiurlwidth':'1600','format':'json'}
    return get('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(p))
def pageimgs(title, lang='en'):
    p = {'action':'query','titles':title,'prop':'images|pageimages','imlimit':'40','piprop':'original|name','redirects':'1','format':'json'}
    return get('https://%s.wikipedia.org/w/api.php?' % lang + urllib.parse.urlencode(p))
for c in ['Yalong Bay', 'Tianya Haijiao', 'Wuzhizhou Island', 'Nanshan Temple (Sanya)', 'Qilou']:
    j = cat(c)
    if isinstance(j, dict) and j.get('query'): print('cat', c, 'n', len(j['query'].get('pages', {})), [p['title'][:40] for p in list(j['query']['pages'].values())[:3]])
    else: print('cat', c, 'NONE', str(j)[:90])
    time.sleep(0.3)
for lang, t in [('en','Yalong Bay'),('en','Tianya Haijiao'),('zh','亚龙湾'),('en','Nanshan Temple (Sanya)')]:
    j = pageimgs(t, lang); pg = next(iter(((j.get('query') or {}).get('pages') or {}).values()), {})
    print('page', lang, t, 'imgs', len(pg.get('images', [])), [i['title'][:36] for i in pg.get('images', [])[:4]], 'orig', (pg.get('original') or {}).get('source','')[-40:])
    time.sleep(0.3)
