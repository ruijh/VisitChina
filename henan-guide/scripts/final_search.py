# -*- coding: utf-8 -*-
"""Low-frequency targeted Commons search for stations still lacking confirmed photos. 1 request / ~10 s, honours 429."""
import os, json, time, re, sys, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'targeted'); os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, '_targeted.log')
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (independent photo audit; low frequency research)'})
API = 'https://commons.wikimedia.org/w/api.php'
def log(s):
    print(s, flush=True); open(LOG, 'a', encoding='utf-8').write(s + '\n')
TERMS = [('bigansi','\u6bd4\u5e72\u5e99'),('taihaoling','\u592a\u660a\u9675'),('neixiang','\u5185\u4e61\u53bf\u8859'),('wuhouci','\u5357\u9633\u6b66\u4faf\u7960'),('erqi','\u4e8c\u4e03\u7eaa\u5ff5\u5854'),('erlitou','\u4e8c\u91cc\u5934\u590f\u90fd\u9057\u5740\u535a\u7269\u9986'),('luoyang-museum','\u6d1b\u9633\u535a\u7269\u9986'),('shanshangan','\u5c71\u9655\u7518\u4f1a\u9986'),('songling','\u5b8b\u9675 \u5de9\u4e49'),('dikengyuan','\u5730\u5751\u9662'),('chenjiagou','\u9648\u5bb6\u6c9f'),('shangqiu','\u5546\u4e18\u53e4\u57ce'),('jigong','\u9e21\u516c\u5c71'),('hangu','\u51fd\u8c37\u5173'),('wangwu-meta','20260730 Wangwu Mountain'),('baligou','\u516b\u91cc\u6c9f \u8f89\u53bf'),('baiyunshan','\u767d\u4e91\u5c71 \u5d69\u53bf'),('nanwanhu','\u5357\u6e7e\u6e56'),('hongqi','\u7ea2\u65d7\u6e20 \u6797\u5dde'),('yaoshan','\u5c27\u5c71 \u9c81\u5c71'),('shennong','\u795e\u519c\u5c71'),('mangdang','\u8292\u7800\u5c71'),('chaya','\u5d56\u5c48\u5c71'),('henanmuseum','\u6cb3\u5357\u535a\u7269\u9662 \u4e3b\u5c55\u9986')]
def strip(s):
    s = re.sub(r'<[^>]*>', ' ', str(s or ''))
    for a,b in [('&amp;','&'),('&quot;','"'),('&#0?39;',"'"),('&lt;','<'),('&gt;','>'),('&nbsp;',' ')]: s = s.replace(a,b)
    return re.sub(r'\s+', ' ', s).strip()
LAST = [0.0]
def api(params, tries=4):
    for i in range(tries):
        w = 10.5 - (time.time() - LAST[0])
        if w > 0: time.sleep(w)
        LAST[0] = time.time()
        try:
            r = S.get(API, params={'format':'json','formatversion':'2',**params}, timeout=40)
            if r.status_code == 429:
                ra = r.headers.get('Retry-After')
                try: d = float(ra)
                except Exception: d = 45.0
                log('   429 wait %.0fs' % d); time.sleep(max(d, 30.0)); continue
            if r.status_code != 200:
                log('   HTTP %s' % r.status_code); time.sleep(20); continue
            return r.json()
        except Exception as e:
            log('   ERR %s' % type(e).__name__); time.sleep(15)
    return None
def mk(pages):
    out = []
    for p in pages or []:
        ii = (p.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
        g = lambda k: strip((em.get(k) or {}).get('value'))
        out.append({'pageid': p.get('pageid'), 'title': p.get('title'), 'width': ii.get('width'), 'height': ii.get('height'), 'size': ii.get('size'), 'mime': ii.get('mime'),
                    'url': ii.get('url'), 'thumburl': ii.get('thumburl'), 'descriptionurl': ii.get('descriptionurl'), 'sha1': ii.get('sha1'),
                    'artist': g('Artist'), 'credit': g('Credit'), 'licenseShort': g('LicenseShortName'), 'licenseUrl': g('LicenseUrl'),
                    'description': g('ImageDescription')[:400], 'categories': g('Categories')[:300], 'dateTime': g('DateTimeOriginal')})
    return out
only = sys.argv[1:] or None
for sid, term in TERMS:
    p = os.path.join(OUT, sid + '.json')
    if only and sid not in only: continue
    if os.path.exists(p):
        try:
            d0 = json.load(open(p, encoding='utf-8'))
            if d0.get('candidateCount', 0) > 0: continue
        except Exception: pass
    if sid == 'wangwu-meta':
        j = api({'action':'query','titles':'File:20260730 Wangwu Mountain.jpg','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
        pages = (j or {}).get('query',{}).get('pages',[]) if j else []
        cs = [x for x in mk(pages) if x['mime'] == 'image/jpeg']
        fs = []
    else:
        j = api({'action':'query','generator':'search','gsrsearch':term,'gsrnamespace':'6','gsrlimit':'16','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
        fs = mk((j or {}).get('query',{}).get('pages',[]) if j else [])
        cs = []
        if not [x for x in fs if x['mime'] == 'image/jpeg' and (x['width'] or 0) >= 1000]:
            j2 = api({'action':'query','generator':'categorymembers','gcmtitle':'Category:'+term,'gcmtype':'file','gcmlimit':'40','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
            cs = mk((j2 or {}).get('query',{}).get('pages',[]) if j2 else [])
    cands = [x for x in (fs + cs) if x['mime'] == 'image/jpeg' and (x['width'] or 0) >= 1000 and (x['height'] or 0) >= 650]
    cands.sort(key=lambda x: -(x['width'] or 0))
    json.dump({'id': sid, 'term': term, 'candidateCount': len(cands), 'fileSearchRaw': len(fs), 'categoryRaw': len(cs), 'candidates': cands, 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    log('%-14s %-22s cand=%d raw=%d/%d :: %s' % (sid, term.encode('unicode_escape').decode()[:22], len(cands), len(fs), len(cs), ' || '.join('%s [%dx%d %s %s]' % (x['title'][:58].encode('unicode_escape').decode()[:90], x['width'], x['height'], (x['licenseShort'] or '').encode('unicode_escape').decode(), (x['artist'] or '')[:18].encode('unicode_escape').decode()) for x in cands[:3])[:300]))
log('TARGETED DONE')
