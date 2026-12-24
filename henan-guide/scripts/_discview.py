# -*- coding: utf-8 -*-
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, 'data', 'research', 'commons-discovery.json')
if not os.path.exists(p): print('NO DISCOVERY FILE'); raise SystemExit
d = json.load(open(p, encoding='utf-8'))
for sid, v in d.items():
    print('== %-16s %-28s qual=%d raw=%d/%d' % (sid, v['term'].encode('unicode_escape').decode()[:28], v['qualifiedJpeg'], v['fileSearchRaw'], v['categoryRaw']))
    for x in v['top'][:4]:
        print('    %s | %dx%d | %s | %s | %s' % (x['title'][:75].encode('unicode_escape').decode()[:110], x['w'], x['h'], (x['lic'] or '').encode('unicode_escape').decode(), (x['artist'] or '')[:22].encode('unicode_escape').decode(), (x['desc'] or '')[:55].encode('unicode_escape').decode()[:80]))
