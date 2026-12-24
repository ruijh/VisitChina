# -*- coding: utf-8 -*-
import os, json, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = os.path.join(ROOT, 'photos', 'candidates')
N = int(os.environ.get('N', '9'))
for sid in sys.argv[1:]:
    d = json.load(open(os.path.join(C, sid + '.json'), encoding='utf-8'))
    print('== %s n=%d' % (sid, d.get('candidateCount', len(d.get('candidates', [])))))
    for i, c in enumerate(d['candidates'][:N]):
        print('  [%d] %s | %dx%d | %.1fMB | %s | %s | %s' % (i, c['title'][:76], c['width'] or 0, c['height'] or 0, (c['size'] or 0)/1048576, c['licenseShort'], (c['artist'] or '')[:26], (c['description'] or '')[:60]))
