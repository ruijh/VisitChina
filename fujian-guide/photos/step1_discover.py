# -*- coding: utf-8 -*-
import json, os, re, sys, time, urllib.parse, urllib.request, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'photos', 'candidates')
UA = 'FujianTravelMapBot/1.0 (independent offline educational 3D map) python-urllib'
HD = {'User-Agent': UA}
def get(url, tries=3, wait=3, timeout=40):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HD), timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            last = f'HTTP {e.code}'
            if e.code in (404, 400): return e.code, b''
            time.sleep(wait + i * wait)
        except Exception as e:
            last = repr(e); time.sleep(wait + i * wait)
    return None, str(last).encode()
def post(params, tries=4, wait=4, timeout=45):
    data = urllib.parse.urlencode(params).encode()
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request('https://commons.wikimedia.org/w/api.php', data=data, headers=HD), timeout=timeout) as r:
                return r.status, r.read()
        except Exception as e:
            last = repr(e); time.sleep(wait + i * wait)
    return None, str(last).encode()
def clean_html(s):
    if not s: return ''
    s = re.sub(r'<[^>]+>', '', str(s))
    return html.unescape(s).strip()
plan = json.load(open(os.path.join(ROOT, 'research', 'station-plan.json'), encoding='utf-8'))['stations']
meta_path = os.path.join(OUT, 'candidates.json')
all_meta = json.load(open(meta_path, encoding='utf-8')) if os.path.exists(meta_path) else {}
only = sys.argv[1] if len(sys.argv) > 1 else None
for st in plan:
    sid = st['id']
    if only and sid != only: continue
    if sid in all_meta and len(all_meta[sid].get('candidates') or []) >= 8:
        print('skip', sid, len(all_meta[sid]['candidates']), flush=True); continue
    titles = []; logs = []
    KW = [k.lower() for k in st.get('kw', [])]
    for cat in st['cats']:
        url = 'https://commons.wikimedia.org/wiki/Category:' + urllib.parse.quote(cat.replace(' ', '_'))
        code, body = get(url, tries=2, wait=3)
        s = body.decode('utf-8', 'ignore') if body and code == 200 else ''
        found = [urllib.parse.unquote(x) for x in re.findall(r'/wiki/(File:[^"#?]+)', s)] if s else []
        logs.append({'kind': 'category', 'name': cat, 'status': code, 'files': len(set(found))})
        print('  cat', cat, code, len(set(found)), flush=True)
        titles.extend(found); time.sleep(1.0)
    for wt in st.get('wiki', []):
        for lang in ('zh', 'en'):
            url = f'https://{lang}.wikipedia.org/w/api.php?action=query&titles=' + urllib.parse.quote(wt) + '&prop=pageimages&piprop=original%7Cname&format=json&redirects=1'
            code, body = get(url, tries=2, wait=2)
            if code == 200:
                try:
                    d = json.loads(body)
                    for p in d.get('query', {}).get('pages', {}).values():
                        if p.get('pageimage'): titles.append('File:' + p['pageimage'])
                    logs.append({'kind': 'wiki', 'lang': lang, 'title': wt, 'status': code})
                except Exception as e:
                    logs.append({'kind': 'wiki', 'lang': lang, 'title': wt, 'status': code, 'error': str(e)})
            else:
                logs.append({'kind': 'wiki', 'lang': lang, 'title': wt, 'status': code})
            time.sleep(0.8)
    seen = set(); uniq = []
    for t in titles:
        t2 = t.replace('_', ' ').strip()
        if not re.search(r'\.(jpe?g|JPE?G)$', t2): continue
        if t2.lower() in seen: continue
        seen.add(t2.lower()); uniq.append(t2)
    def score(t):
        tl = t.lower(); return sum(1 for k in KW if k in tl)
    uniq.sort(key=lambda t: (-score(t), len(t)))
    uniq_hot = [t for t in uniq if score(t) > 0][:36]
    uniq_cold = [t for t in uniq if score(t) == 0][:12]
    uniq = uniq_hot + uniq_cold
    print('station', sid, 'unique jpeg titles', len(uniq), 'hot', len(uniq_hot), flush=True)
    cands = []
    for i in range(0, len(uniq), 18):
        chunk = uniq[i:i+18]
        code, body = post({'action': 'query', 'titles': '|'.join(chunk), 'prop': 'imageinfo', 'iiprop': 'url|extmetadata|size|mime', 'iiurlwidth': '1400', 'format': 'json'})
        if code != 200:
            print('  imageinfo failed', code, body[:120], flush=True); logs.append({'kind': 'imageinfo', 'status': code, 'error': body[:160].decode('utf-8','ignore')}); continue
        d = json.loads(body)
        for p in d.get('query', {}).get('pages', {}).values():
            ii = (p.get('imageinfo') or [None])[0]
            if not ii: continue
            em = ii.get('extmetadata', {})
            cands.append({'title': p.get('title'), 'w': ii.get('width'), 'h': ii.get('height'), 'mime': ii.get('mime'), 'bytes': ii.get('size'), 'url': ii.get('url'), 'thumburl': ii.get('thumburl'), 'page': ii.get('descriptionurl'), 'artistRaw': (em.get('Artist') or {}).get('value', ''), 'artist': clean_html((em.get('Artist') or {}).get('value', '')), 'license': clean_html((em.get('LicenseShortName') or {}).get('value', '')), 'licenseUrl': (em.get('LicenseUrl') or {}).get('value', ''), 'credit': clean_html((em.get('Credit') or {}).get('value', '')), 'description': clean_html((em.get('ImageDescription') or {}).get('value', ''))[:300], 'date': clean_html((em.get('DateTimeOriginal') or {}).get('value', ''))[:60], 'categories': clean_html((em.get('Categories') or {}).get('value', ''))[:500], 'usageTerms': clean_html((em.get('UsageTerms') or {}).get('value', ''))})
        time.sleep(2.5)
    cands.sort(key=lambda c: (-(min(c['w'] or 0, c['h'] or 0) >= 800), -(c['w'] or 0)))
    all_meta[sid] = {'id': sid, 'name': st['name'], 'logs': logs, 'candidates': cands}
    json.dump(all_meta, open(meta_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('  saved', sid, 'candidates', len(cands), flush=True)
print('DONE', flush=True)