# -*- coding: utf-8 -*-
import os, json, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def esc(s): return str(s).encode('unicode_escape').decode()
print('== scripts ==', len(glob.glob(os.path.join(ROOT,'scripts','*'))))
for d in ['photos/candidates','data/research/targeted','data/research','photos']:
    p = os.path.join(ROOT, d)
    fs = sorted(os.listdir(p)) if os.path.isdir(p) else []
    print('==', d, len(fs), [esc(x) for x in fs][:60])
T = os.path.join(ROOT,'data','research','targeted')
for f in sorted(glob.glob(os.path.join(T,'*.json'))):
    d = json.load(open(f, encoding='utf-8'))
    print('TARGET', d['id'], 'cand', d.get('candidateCount'), 'failed', d.get('failed'), 'raw', d.get('fileSearchRaw'), d.get('categoryRaw'))
    for c in d.get('candidates', [])[:4]:
        print('   ', esc(c['title'])[:95], c['width'], c['height'], esc(c.get('licenseShort'))[:16], esc((c.get('artist') or '')[:24]))
print('== targeted log boot exists', os.path.exists(os.path.join(ROOT,'data','research','_targeted_boot.txt')))
