# -*- coding: utf-8 -*-
import os, json, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'photos', 'candidates')
ids = ['longmen-shiku','shaolin-si','laojunshan','yuntaishan','yinxu','baimasi','henan-museum','qingming-shangheyuan','kaifengfu','daxiangguosi','taihang-daxiagu','hongqi-qu','longtan-daxiagu','yaoshan','shennongshan','mangdangshan','chayashan','jigongshan','wangwushan','hangu-guan']
only = sys.argv[1:] or ids
N = int(os.environ.get('N', '8'))
for sid in only:
    p = os.path.join(D, sid + '.json')
    if not os.path.exists(p): print('MISSING', sid); continue
    d = json.load(open(p, encoding='utf-8'))
    print('== %s | %s | n=%d | cats=%s' % (sid, d['name'].encode('unicode_escape').decode(), d['candidateCount'], str([c['category'] for c in d.get('categoriesTried', [])]).encode('unicode_escape').decode()))
    for i, c in enumerate(d['candidates'][:N]):
        print('  [%d] %s | %dx%d | %.1fMB | %s | %s | %s' % (i, c['title'].encode('unicode_escape').decode(), c['width'] or 0, c['height'] or 0, (c['size'] or 0)/1048576, (c['licenseShort'] or '').encode('unicode_escape').decode(), (c['artist'] or '')[:28].encode('unicode_escape').decode(), (c['description'] or '')[:80].encode('unicode_escape').decode()))
# stray dir check
for p in ['E:/3D%E5%9C%B0%E5%9B%BE', 'E:/\u0033D%E5%9C%B0%E5%9B%BE']:
    print('STRAY?', p, os.path.exists(p))
print('cand files:', len([f for f in os.listdir(D) if f.endswith('.json')]))
