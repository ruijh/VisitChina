# -*- coding: utf-8 -*-
"""Fetch zh/en Wikipedia plain-text intros for resolved station articles -> research/raw/wiki-extracts.json"""
import os, json, time, requests
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'research', 'raw')
UA = {'User-Agent': 'shaanxi-guide-research/1.0 (offline travel-map study)'}
cache = json.load(open(os.path.join(RAW,'coords-cache.json'), encoding='utf-8'))
OUT = os.path.join(RAW,'wiki-extracts.json')
res = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
def extract(lang, title):
    for i in range(3):
        try:
            r = requests.get('https://%s.wikipedia.org/w/api.php' % lang, params={'action':'query','prop':'extracts','explaintext':1,'exintro':1,'redirects':1,'titles':title,'format':'json','formatversion':2}, headers=UA, timeout=25)
            if r.status_code == 200:
                pg = (r.json().get('query',{}).get('pages') or [{}])[0]
                return {'title': pg.get('title'), 'url': 'https://%s.wikipedia.org/wiki/%s' % (lang, str(pg.get('title','')).replace(' ','_')), 'extract': (pg.get('extract') or '')[:1500]}
        except Exception as e: pass
        time.sleep(1.2*(i+1))
    return None
for sid, e in cache.items():
    if sid in res: continue
    item = {}
    for lang, key in (('zh','zh'), ('en','en')):
        arr = e.get(key) or []
        t = None
        for w in arr:
            if w.get('resolved') and not w.get('missing'): t = w['resolved']; break
        if t:
            x = extract(lang, t)
            if x: item[key+'Title'] = x['title']; item[key+'Url'] = x['url']; item[key+'Extract'] = x['extract']; item[key+'Len'] = len(x['extract'])
            time.sleep(0.5)
    res[sid] = item
    json.dump(res, open(OUT,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    print(sid, 'zh', item.get('zhTitle'), item.get('zhLen',0), '| en', item.get('enTitle'), item.get('enLen',0), '|', (item.get('zhExtract') or '')[:46].replace('\n',' '), flush=True)
print('EXTRACTS', len(res))
