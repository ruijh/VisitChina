# -*- coding: utf-8 -*-
import os, json, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fp = os.path.join(ROOT, 'research', 'sources_check.json'); j = json.load(open(fp, encoding='utf-8'))
for r in j['results']:
    if r['ok']: continue
    if r['url'] == 'https://zh.wikipedia.org/wiki/海口骑楼老街':
        r['status'] = 404; r['note'] = 'zh.wikipedia page 404 at check time'; continue
    cmd = ['curl.exe', '-s', '-o', 'NUL', '-L', '-m', '20', '-A', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', '-w', '%{http_code}', r['url']]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        code = (p.stdout or '').strip(); r['curlStatus'] = code; r['ok'] = code.isdigit() and 200 <= int(code) < 400; r['note'] = 'urllib failed (TLS/reset); verified with curl.exe'
    except Exception as e:
        r['curlError'] = str(e)[:80]
    print(r['url'][:60], '->', r.get('curlStatus'), r['ok'])
j['ok'] = sum(1 for r in j['results'] if r['ok'])
j['note'] = 'urllib check + curl.exe fallback for gov portals with local TLS chain/reset issues; Wikipedia 海口骑楼老街 404 recorded and replaced by 海口市 page in station data'
json.dump(j, open(fp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TOTAL', j['total'], 'OK', j['ok'])
