# -*- coding: utf-8 -*-
import os, json, time, re, sys, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'targeted'); os.makedirs(OUT, exist_ok=True)
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (independent photo audit; low frequency research)'})
API = 'https://commons.wikimedia.org/w/api.php'
TESTS = sys.argv[1:] or ['bigansi','taihaoling','neixiang','wuhouci','erqi','erlitou','shanshangan','wangwu-meta']
TERMS = {'bigansi':'\u6bd4\u5e72\u5e99','taihaoling':'\u592a\u660a\u9675','neixiang':'\u5185\u4e61\u53bf\u8859','wuhouci':'\u5357\u9633\u6b66\u4faf\u7960','erqi':'\u4e8c\u4e03\u7eaa\u5ff5\u5854','erlitou':'\u4e8c\u91cc\u5934\u590f\u90fd\u9057\u5740\u535a\u7269\u9986','luoyang-museum':'\u6d1b\u9633\u535a\u7269\u9986','shanshangan':'\u5c71\u9655\u7518\u4f1a\u9986','songling':'\u5b8b\u9675 \u5de9\u4e49','dikengyuan':'\u5730\u5751\u9662','chenjiagou':'\u9648\u5bb6\u6c9f','shangqiu':'\u5546\u4e18\u53e4\u57ce','jigong':'\u9e21\u516c\u5c71','hangu':'\u51fd\u8c37\u5173','wangwu-meta':'20260730 Wangwu Mountain','baligou':'\u516b\u91cc\u6c9f','nanwanhu':'Nanwan Lake','baiyunshan':'Baiyun Mountain Henan','taihang':'Taihang Grand Canyon'}
def strip(s):
    s = re.sub(r'<[^>]*>', ' ', str(s or ''))
    for a,b in [('&amp;','&'),('&quot;','"'),('&#0?39;',"'"),('&lt;','<'),('&gt;','>'),('&nbsp;',' ')]: s = s.replace(a,b)
    return re.sub(r'\s+', ' ', s).strip()
def get(params, tries=3):
    for i in range(tries):
        try:
            r = S.get(API, params={'format':'json','formatversion':'2',**params}, timeout=35)
            if r.status_code == 200: return r.json(), None
            if r.status_code == 429:
                ra = r.headers.get('Retry-After') or ''
                wait = 35.0
                print('   429 Retry-After=%r -> wait %.0fs' % (ra, wait), flush=True); time.sleep(wait); continue
            print('   HTTP', r.status_code, flush=True); time.sleep(15)
        except Exception as e:
            print('   ERR', type(e).__name__, flush=True); time.sleep(10)
    return None, 'failed'
def mk(pages):
    out = []
    for p in pages or []:
        ii = (p.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
        g = lambda k: strip((em.get(k) or {}).get('value'))
        out.append({'pageid': p.get('pageid'), 'title': p.get('title'), 'width': ii.get('width'), 'height': ii.get('height'), 'size': ii.get('size'), 'mime': ii.get('mime'), 'url': ii.get('url'), 'thumburl': ii.get('thumburl'), 'descriptionurl': ii.get('descriptionurl'), 'sha1': ii.get('sha1'), 'artist': g('Artist'), 'credit': g('Credit'), 'licenseShort': g('LicenseShortName'), 'licenseUrl': g('LicenseUrl'), 'description': g('ImageDescription')[:400], 'categories': g('Categories')[:300], 'dateTime': g('DateTimeOriginal')})
    return out
for sid in TESTS:
    term = TERMS[sid]
    if sid == 'wangwu-meta':
        j, err = get({'action':'query','titles':'File:20260730 Wangwu Mountain.jpg','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
        pages = mk((j or {}).get('query',{}).get('pages',[]) if j else []); fs = [x for x in pages if x['mime']=='image/jpeg']; cs = []
    else:
        j, err = get({'action':'query','generator':'search','gsrsearch':term,'gsrnamespace':'6','gsrlimit':'12','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
        fs = mk((j or {}).get('query',{}).get('pages',[]) if j else []); cs = []; err2 = None
        if err is None and not [x for x in fs if x['mime']=='image/jpeg' and (x['width'] or 0) >= 1000]:
            time.sleep(8)
            j2, err2 = get({'action':'query','generator':'categorymembers','gcmtitle':'Category:'+term,'gcmtype':'file','gcmlimit':'30','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
            cs = mk((j2 or {}).get('query',{}).get('pages',[]) if j2 else [])
        err = err or err2
    cands = [x for x in (fs + cs) if x['mime'] == 'image/jpeg' and (x['width'] or 0) >= 1000 and (x['height'] or 0) >= 650]
    cands.sort(key=lambda x: -(x['width'] or 0))
    doc = {'id': sid, 'term': term, 'failed': err, 'candidateCount': len(cands), 'fileSearchRaw': len(fs), 'categoryRaw': len(cs), 'candidates': cands, 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    if err is None or cands: json.dump(doc, open(os.path.join(OUT, sid + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%-14s %-20s err=%s cand=%d raw=%d/%d' % (sid, term.encode('unicode_escape').decode()[:20], err, len(cands), len(fs), len(cs)), flush=True)
    for x in cands[:5]: print('     %s | %dx%d | %s | %s | %s' % (x['title'][:64].encode('unicode_escape').decode()[:100], x['width'], x['height'], (x['licenseShort'] or '').encode('unicode_escape').decode()[:14], (x['artist'] or '')[:24].encode('unicode_escape').decode(), (x['description'] or '')[:56].encode('unicode_escape').decode()[:80]), flush=True)
    time.sleep(12)
print('DONE')
