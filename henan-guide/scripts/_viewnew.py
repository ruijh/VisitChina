# -*- coding: utf-8 -*-
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, 'data', 'research', 'targeted')
def show(fn, n=6):
    d = json.load(open(os.path.join(T, fn), encoding='utf-8'))
    print('==', fn, d.get('candidateCount'), d.get('term') or d.get('category'))
    for c in d.get('candidates', [])[:n]:
        print('  %s | %dx%d | %s | %s | %s | %s' % (c['title'], c.get('width') or 0, c.get('height') or 0, c.get('licenseShort'), (c.get('artist') or '')[:26], (c.get('description') or '')[:70], c.get('foundBy') or ''))
for fn in ['erqi_cat.json', 'luoyangmuseum_cat.json', 'taihaoling.json', 'wangwu-meta.json']:
    show(fn)
