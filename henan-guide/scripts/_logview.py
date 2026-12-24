# -*- coding: utf-8 -*-
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, 'photos', 'candidates', '_search-log2.txt')
b = open(p, 'rb').read()
for enc in ('utf-16', 'utf-8', 'mbcs'):
    try:
        t = b.decode(enc); break
    except Exception as e:
        t = None
if t is None: t = b.decode('utf-8', 'ignore')
lines = [l.strip() for l in t.replace('\r', '').split('\n') if l.strip()]
print('log lines', len(lines))
for l in lines:
    if l.startswith('==') or l.startswith('ALL DONE') or 'api failed' in l or 'Traceback' in l or 'Error' in l:
        print(l[:200].encode('unicode_escape').decode())
print('--- tail ---')
for l in lines[-6:]:
    print(l[:160].encode('unicode_escape').decode())
g = os.path.join(ROOT, 'photos', 'candidates')
print('files:', sorted(f for f in os.listdir(g) if f.endswith('.json')))
