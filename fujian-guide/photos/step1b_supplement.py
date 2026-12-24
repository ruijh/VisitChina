# -*- coding: utf-8 -*-
import json, os, re, sys, time, urllib.parse, urllib.request, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, 'photos', 'candidates')
HD = {'User-Agent': 'FujianTravelMapBot/1.0 (independent offline educational 3D map) python-urllib'}
def clean_html(s):
    return html.unescape(re.sub(r'<[^>]+>', '', str(s or ''))).strip()
def post(params, tries=5):
    data = urllib.parse.urlencode(params).encode(); last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request('https://commons.wikimedia.org/w/api.php', data=data, headers=HD), timeout=45) as r: return r.status, r.read()
        except Exception as e: last = e; time.sleep(5 + i * 5)
    return None, repr(last).encode()
extra = json.load(open(os.path.join(ROOT, 'photos', 'extra_titles.json'), encoding='utf-8'))
meta_path = os.path.join(CAND, 'candidates.json'); meta = json.load(open(meta_path, encoding='utf-8'))
for sid, titles in extra.items():
    cur = meta.setdefault(sid, {'id': sid, 'name': sid, 'logs': [], 'candidates': []})
    have = {c['title'] for c in cur['candidates']}
    uniq = []; seen = set()
    for t in titles:
        t = t.replace('_', ' ').strip()
        if not re.search(r'\.(jpe?g|jpeg)$', t, re.I): continue
        if t in seen or t in have: continue
        seen.add(t); uniq.append(t)
    print(sid, 'extra', len(uniq), flush=True)
    for i in range(0, len(uniq), 18):
        chunk = uniq[i:i+18]
        code, body = post({'action': 'query', 'titles': '|'.join(chunk), 'prop': 'imageinfo', 'iiprop': 'url|extmetadata|size|mime', 'iiurlwidth': '1400', 'format': 'json'})
        if code != 200: print('  fail', code, body[:120], flush=True); cur['logs'].append({'kind': 'imageinfo-extra', 'status': code}); continue
        d = json.loads(body)
        for p in d.get('query', {}).get('pages', {}).values():
            ii = (p.get('imageinfo') or [None])[0]
            if not ii: continue
            em = ii.get('extmetadata', {})
            cur['candidates'].append({'title': p.get('title'), 'w': ii.get('width'), 'h': ii.get('height'), 'mime': ii.get('mime'), 'bytes': ii.get('size'), 'url': ii.get('url'), 'thumburl': ii.get('thumburl'), 'page': ii.get('descriptionurl'), 'artistRaw': (em.get('Artist') or {}).get('value', ''), 'artist': clean_html((em.get('Artist') or {}).get('value', '')), 'license': clean_html((em.get('LicenseShortName') or {}).get('value', '')), 'licenseUrl': (em.get('LicenseUrl') or {}).get('value', ''), 'credit': clean_html((em.get('Credit') or {}).get('value', '')), 'description': clean_html((em.get('ImageDescription') or {}).get('value', ''))[:300], 'date': clean_html((em.get('DateTimeOriginal') or {}).get('value', ''))[:60], 'categories': clean_html((em.get('Categories') or {}).get('value', ''))[:500], 'usageTerms': clean_html((em.get('UsageTerms') or {}).get('value', ''))})
        time.sleep(3)
    cur['candidates'].sort(key=lambda c: (-(min(c['w'] or 0, c['h'] or 0) >= 800), -(c['w'] or 0)))
    print('  total', len(cur['candidates']), flush=True)
    json.dump(meta, open(meta_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SUPPLEMENT DONE')