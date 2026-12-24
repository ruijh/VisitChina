# -*- coding: utf-8 -*-
"""Patient Commons category-members lookup (English category names) for gap stations. Background, incremental."""
import os, json, time, re, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'targeted'); LOG = os.path.join(OUT, '_cats.log')
S = requests.Session(); S.headers.update({'User-Agent':'Mozilla/5.0 (compatible; henan-guide-research/1.0; educational photo audit; low frequency)'})
API = 'https://commons.wikimedia.org/w/api.php'
def log(s): open(LOG, 'a', encoding='utf-8').write(s + '\n'); print(s, flush=True)
CATS = [('erqi_cat','Erqi Memorial Tower'),('bigansi_cat','Bigan Temple'),('taihaoling_cat','Taihao Mausoleum'),('erlitou_cat','Erlitou'),('hangu_cat','Hangu Pass'),('jigong_cat','Jigong Mountain'),('shanshangan_cat','Shanshangan Guild Hall'),('luoyangmuseum_cat','Luoyang Museum'),('chenjiagou_cat','Chenjiagou'),('jingziguan_cat','Jingziguan'),('songling_cat','Song Tombs'),('hongqi_cat','Red Flag Canal'),('wanxian_cat','Wanxian Mountain'),('guoliang_cat','Guoliang Tunnel'),('taihang_cat','Taihang Mountains')]
def strip(s):
    s = re.sub(r'<[^>]*>', ' ', str(s or ''))
    for a,b in [('&amp;','&'),('&quot;','"'),('&#0?39;',"'"),('&lt;','<'),('&gt;','>'),('&nbsp;',' ')]: s = s.replace(a,b)
    return re.sub(r'\s+', ' ', s).strip()
def get(params, tries=3):
    for i in range(tries):
        try:
            r = S.get(API, params={'format':'json','formatversion':'2',**params}, timeout=35)
            if r.status_code == 200: return r.json()
            if r.status_code == 429:
                ra = r.headers.get('Retry-After') or ''
                try: w = float(ra)
                except Exception: w = 40.0
                w = min(70.0, max(28.0, w + 5)); log('   429 wait %.0fs' % w); time.sleep(w); continue
            time.sleep(15)
        except Exception as e:
            log('   ERR %s' % type(e).__name__); time.sleep(10)
    return None
def mk(pages):
    out = []
    for p in pages or []:
        ii = (p.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
        g = lambda k: strip((em.get(k) or {}).get('value'))
        out.append({'pageid': p.get('pageid'), 'title': p.get('title'), 'width': ii.get('width'), 'height': ii.get('height'), 'size': ii.get('size'), 'mime': ii.get('mime'), 'url': ii.get('url'), 'thumburl': ii.get('thumburl'), 'descriptionurl': ii.get('descriptionurl'), 'sha1': ii.get('sha1'), 'artist': g('Artist'), 'credit': g('Credit'), 'licenseShort': g('LicenseShortName'), 'licenseUrl': g('LicenseUrl'), 'description': g('ImageDescription')[:400], 'categories': g('Categories')[:300], 'dateTime': g('DateTimeOriginal')})
    return out
log('CATS START')
for sid, cat in CATS:
    p = os.path.join(OUT, sid + '.json')
    if os.path.exists(p):
        try:
            if json.load(open(p, encoding='utf-8')).get('candidateCount', 0) > 0: log('skip ' + sid); continue
        except Exception: pass
    j = get({'action':'query','generator':'categorymembers','gcmtitle':'Category:'+cat,'gcmtype':'file','gcmlimit':'50','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
    fs = mk((j or {}).get('query',{}).get('pages',[]) if j else [])
    cands = [x for x in fs if x['mime'] == 'image/jpeg' and (x['width'] or 0) >= 1000 and (x['height'] or 0) >= 650]
    cands.sort(key=lambda x: -(x['width'] or 0))
    json.dump({'id': sid, 'category': cat, 'candidateCount': len(cands), 'raw': len(fs), 'candidates': cands, 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    log('%-16s %-24s cand=%d raw=%d :: %s' % (sid, cat, len(cands), len(fs), ' || '.join('%s [%dx%d %s]' % (x['title'][:44].encode('unicode_escape').decode()[:64], x['width'], x['height'], (x['licenseShort'] or '')[:14]) for x in cands[:3])[:260]))
    time.sleep(24)
log('CATS DONE')
