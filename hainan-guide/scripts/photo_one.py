# -*- coding: utf-8 -*-
"""Add candidates for one station from explicit Commons categories: python photo_one.py <sid> <cat> [cat...]"""
import os, sys, json, time, re, hashlib, urllib.request, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'research'); CAND = os.path.join(ROOT, 'photos', 'candidates'); os.makedirs(CAND, exist_ok=True)
UA = 'HainanTravelMapResearch/1.0 (local research; single-file travel map)'
sid = sys.argv[1]; cats = sys.argv[2:]
def api(host, params):
    p = dict(params); p['format'] = 'json'; u = 'https://%s/w/api.php?%s' % (host, urllib.parse.urlencode(p))
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=20) as r: return json.loads(r.read().decode('utf-8'))
        except Exception as e:
            err = e; time.sleep(7.0 * (k + 1) if '429' in str(e) else 1.0 * (k + 1))
    return {'error': str(err)}
def shtml(s): return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s or '')).strip()
titles = []
for c in cats:
    j = api('commons.wikimedia.org', {'action':'query','generator':'categorymembers','gcmtitle':'Category:'+c,'gcmtype':'file','gcmlimit':'30','prop':'imageinfo','iiprop':'mime|size'})
    pgs = sorted(((j.get('query') or {}).get('pages') or {}).values(), key=lambda p: p.get('index', 99))
    for pg in pgs:
        ii = (pg.get('imageinfo') or [{}])[0]
        if ii.get('mime') == 'image/jpeg' and (ii.get('width') or 0) >= 800 and pg.get('title') not in titles: titles.append(pg.get('title'))
    print('cat', c, len(pgs), 'pool now', len(titles), str(j.get('error', ''))[:40]); time.sleep(1.5)
cands = []
for i in range(0, len(titles), 15):
    j = api('commons.wikimedia.org', {'action':'query','titles':'|'.join(titles[i:i+15]),'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
    for pg in ((j.get('query') or {}).get('pages') or {}).values():
        ii = (pg.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
        g = lambda k: shtml((em.get(k) or {}).get('value', ''))
        if ii.get('mime') != 'image/jpeg': continue
        cands.append({'title': pg.get('title'), 'width': ii.get('width'), 'height': ii.get('height'), 'url': ii.get('url'), 'thumburl': ii.get('thumburl'), 'thumbwidth': ii.get('thumbwidth'), 'thumbheight': ii.get('thumbheight'), 'descriptionurl': ii.get('descriptionurl'), 'artist': g('Artist'), 'license': g('LicenseShortName'), 'licenseUrl': g('LicenseUrl'), 'usageTerms': g('UsageTerms'), 'credit': g('Credit'), 'description': g('ImageDescription')[:300], 'date': g('DateTimeOriginal')})
    time.sleep(0.25)
order = {t: i for i, t in enumerate(titles)}; cands.sort(key=lambda x: order.get(x['title'], 999)); cands = cands[:6]
for k, c in enumerate(cands[:3]):
    fp = os.path.join(CAND, '%s_%d.jpg' % (sid, k))
    for a in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(c['thumburl'], headers={'User-Agent': UA}), timeout=50) as r: b = r.read()
            open(fp, 'wb').write(b); from PIL import Image
            im = Image.open(fp); im.load(); c['local'] = 'photos/candidates/%s_%d.jpg' % (sid, k); c['localSha256'] = hashlib.sha256(b).hexdigest(); c['localSize'] = list(im.size); c['bytes'] = len(b); break
        except Exception as e: c['localError'] = str(e)[:100]; time.sleep(1.2)
fp_json = os.path.join(RES, 'photo_candidates.json'); allc = json.load(open(fp_json, encoding='utf-8'))
allc[sid] = {'explicitCats': cats, 'titlesPool': len(titles), 'candidates': cands}
json.dump(allc, open(fp_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RESULT', sid, 'pool', len(titles), 'hits', len(cands), 'dl', sum(1 for c in cands if c.get('local')), [ (c['title'] or '')[5:36] for c in cands[:3] ])
