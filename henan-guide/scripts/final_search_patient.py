# -*- coding: utf-8 -*-
"""Patient single-query Commons search (background): ~40s spacing, 429 wait, incremental save."""
import os, json, time, re, sys, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'targeted'); os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, '_patient.log')
S = requests.Session(); S.headers.update({'User-Agent':'Mozilla/5.0 (compatible; henan-guide-research/1.0; educational photo audit; low frequency)'})
API = 'https://commons.wikimedia.org/w/api.php'
def log(s): open(LOG, 'a', encoding='utf-8').write(s + '\n'); print(s, flush=True)
TERMS = [('erlitou','\u4e8c\u91cc\u5934\u590f\u90fd\u9057\u5740\u535a\u7269\u9986'),('erqi','\u4e8c\u4e03\u7eaa\u5ff5\u5854'),('bigansi','\u6bd4\u5e72\u5e99'),('taihaoling','\u592a\u660a\u9675'),('shanshangan','\u5c71\u9655\u7518\u4f1a\u9986'),('luoyang-museum','\u6d1b\u9633\u535a\u7269\u9986'),('wangwu-meta','20260730 Wangwu Mountain'),('dikengyuan','\u5730\u5751\u9662'),('chenjiagou','\u9648\u5bb6\u6c9f'),('jigong','\u9e21\u516c\u5c71'),('hangu','\u51fd\u8c37\u5173'),('songling','\u5b8b\u9675 \u5de9\u4e49'),('shangqiu','\u5546\u4e18\u53e4\u57ce'),('mangdang','\u8292\u7800\u5c71'),('hongqi','\u7ea2\u65d7\u6e20'),('chaya','\u5d56\u5c48\u5c71'),('shennong','\u795e\u519c\u5c71')]
def strip(s):
    s = re.sub(r'<[^>]*>', ' ', str(s or ''))
    for a,b in [('&amp;','&'),('&quot;','"'),('&#0?39;',"'"),('&lt;','<'),('&gt;','>'),('&nbsp;',' ')]: s = s.replace(a,b)
    return re.sub(r'\s+', ' ', s).strip()
def get(params, tries=4):
    for i in range(tries):
        try:
            r = S.get(API, params={'format':'json','formatversion':'2',**params}, timeout=35)
            if r.status_code == 200: return r.json()
            if r.status_code == 429:
                ra = r.headers.get('Retry-After') or ''
                try: w = float(ra)
                except Exception: w = 40.0
                w = min(70.0, max(30.0, w + 5)); log('   429 wait %.0fs (%s)' % (w, params.get('action'))); time.sleep(w); continue
            time.sleep(15)
        except Exception as e:
            log('   ERR %s' % type(e).__name__); time.sleep(12)
    return None
def mk(pages):
    out = []
    for p in pages or []:
        ii = (p.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
        g = lambda k: strip((em.get(k) or {}).get('value'))
        out.append({'pageid': p.get('pageid'), 'title': p.get('title'), 'width': ii.get('width'), 'height': ii.get('height'), 'size': ii.get('size'), 'mime': ii.get('mime'), 'url': ii.get('url'), 'thumburl': ii.get('thumburl'), 'descriptionurl': ii.get('descriptionurl'), 'sha1': ii.get('sha1'), 'artist': g('Artist'), 'credit': g('Credit'), 'licenseShort': g('LicenseShortName'), 'licenseUrl': g('LicenseUrl'), 'description': g('ImageDescription')[:400], 'categories': g('Categories')[:300], 'dateTime': g('DateTimeOriginal')})
    return out
log('PATIENT START %s' % time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
for sid, term in TERMS:
    p = os.path.join(OUT, sid + '.json')
    if os.path.exists(p):
        try:
            d0 = json.load(open(p, encoding='utf-8'))
            if d0.get('candidateCount', 0) > 0: log('skip ' + sid + ' (already has candidates)'); continue
        except Exception: pass
    if sid == 'wangwu-meta':
        j = get({'action':'query','titles':'File:20260730 Wangwu Mountain.jpg','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
        fs = [x for x in mk((j or {}).get('query',{}).get('pages',[]) if j else []) if x['mime'] == 'image/jpeg']; cs = []
    else:
        j = get({'action':'query','generator':'search','gsrsearch':term,'gsrnamespace':'6','gsrlimit':'14','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
        fs = mk((j or {}).get('query',{}).get('pages',[]) if j else []); cs = []
    cands = [x for x in (fs + cs) if x['mime'] == 'image/jpeg' and (x['width'] or 0) >= 1000 and (x['height'] or 0) >= 650]
    cands.sort(key=lambda x: -(x['width'] or 0))
    json.dump({'id': sid, 'term': term, 'candidateCount': len(cands), 'raw': len(fs), 'candidates': cands, 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    log('%-14s cand=%d raw=%d :: %s' % (sid, len(cands), len(fs), ' || '.join('%s [%dx%d %s]' % (x['title'][:50].encode('unicode_escape').decode()[:72], x['width'], x['height'], (x['licenseShort'] or '')[:12]) for x in cands[:3])[:280]))
    time.sleep(38)
log('PATIENT DONE')
