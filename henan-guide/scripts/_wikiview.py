# -*- coding: utf-8 -*-
import os, json, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.join(ROOT, 'data', 'research', 'wiki')
for p in sorted(glob.glob(os.path.join(W, 'zh_*.json'))):
    d = json.load(open(p, encoding='utf-8'))
    co = (d.get('coordinates') or [{}])[0]
    print('%s | %s | %s,%s | %d chars' % (os.path.basename(p), (d.get('title') or '').encode('unicode_escape').decode(), co.get('lon'), co.get('lat'), len(d.get('extract') or '')))
