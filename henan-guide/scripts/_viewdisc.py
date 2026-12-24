# -*- coding: utf-8 -*-
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(ROOT, 'data', 'research', 'commons-discovery.json'), encoding='utf-8'))
for sid in ['guanlin', 'zhongyuemiao', 'songyang', 'gaocheng', 'spring-buddha']:
    print('==', sid)
    for x in d[sid]['top']:
        print('  %s | %dx%d | %s | %s | %s' % (x['title'], x['w'], x['h'], x['lic'], (x['artist'] or '')[:30], (x['desc'] or '')[:50]))
T = os.path.join(ROOT, 'data', 'research', 'targeted', 'neixiang.json')
n = json.load(open(T, encoding='utf-8'))
print('== neixiang')
for x in n['candidates'][:6]:
    print('  %s | %dx%d | %s | %s | %s' % (x['title'], x['width'], x['height'], x['licenseShort'], (x['artist'] or '')[:30], (x['description'] or '')[:50]))
