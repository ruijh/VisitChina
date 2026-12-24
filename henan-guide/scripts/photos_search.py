# -*- coding: utf-8 -*-
"""Slow, rate-limit-aware Wikimedia Commons candidate search (images only, metadata + candidate records)."""
import os, json, time, re, sys, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'photos', 'candidates'); os.makedirs(OUT, exist_ok=True)
S = requests.Session(); S.headers.update({'User-Agent': 'henan-guide-research/1.0 (independent photo audit; educational research; low rate)'})
API = 'https://commons.wikimedia.org/w/api.php'
STATIONS = [
 ('longmen-shiku','龙门石窟','洛阳市',['Longmen Grottoes','龙门石窟'],['Longmen Grottoes','Fengxian Temple']),
 ('shaolin-si','少林寺','郑州市',['Shaolin Monastery','少林寺'],['Shaolin Monastery','Shaolin Monastery Mahavira Hall']),
 ('laojunshan','老君山','洛阳市',['Laojun Mountain Luanchuan','老君山 栾川'],['Laojun Mountain (Luanchuan)','Laojun Mountain']),
 ('yuntaishan','云台山','焦作市',['Yuntai Mountain Henan','云台山 焦作'],['Yuntai Mountain, Henan','Hongshi Gorge']),
 ('yinxu','殷墟','安阳市',['Yinxu','殷墟'],['Yinxu']),
 ('baimasi','白马寺','洛阳市',['White Horse Temple Luoyang','白马寺'],['White Horse Temple']),
 ('henan-museum','河南博物院','郑州市',['Henan Museum Zhengzhou','河南博物院 郑州'],['Henan Museum']),
 ('qingming-shangheyuan','清明上河园','开封市',['Millennium City Park Kaifeng','清明上河园'],['Millennium City Park']),
 ('kaifengfu','开封府','开封市',['Kaifeng Fu','开封府'],['Kaifeng Fu']),
 ('daxiangguosi','大相国寺','开封市',['Daxiangguo Temple','大相国寺'],['Daxiangguo Temple']),
 ('taihang-daxiagu','太行大峡谷','安阳市',['Taihang Grand Canyon Linzhou','林州太行大峡谷'],['Taihang Mountain, Linzhou']),
 ('hongqi-qu','红旗渠','安阳市',['Red Flag Canal','红旗渠'],['Red Flag Canal']),
 ('longtan-daxiagu','龙潭大峡谷','洛阳市',['Longtan Grand Canyon','龙潭大峡谷'],['Longtan Grand Canyon']),
 ('yaoshan','尧山','平顶山市',['Yaoshan Henan','尧山 鲁山'],['Yaoshan']),
 ('shennongshan','神农山','焦作市',['Shennong Mountain Henan','神农山'],['Shennong Mountain']),
 ('mangdangshan','芒砀山','商丘市',['Mangdang Mountain','芒砀山'],['Mangdang Mountain','Mangdangshan']),
 ('chayashan','嵖岈山','驻马店市',['Chaya Mountain','嵖岈山'],['Chaya Mountain','Chayashan']),
 ('jigongshan','鸡公山','信阳市',['Jigong Mountain','鸡公山'],['Jigong Mountain','Jigongshan']),
 ('wangwushan','王屋山','济源市',['Wangwu Mountain','王屋山'],['Wangwu Mountain']),
 ('hangu-guan','函谷关','三门峡市',['Hangu Pass','函谷关'],['Hangu Pass','Hangu Guan']),
]
def strip(s):
    s = re.sub(r'<[^>]*>', ' ', str(s or ''))
    for a,b in [('&amp;','&'),('&quot;','"'),('&#0?39;',"'"),('&lt;','<'),('&gt;','>'),('&nbsp;',' ')]: s = s.replace(a,b)
    return re.sub(r'\s+', ' ', s).strip()
LAST = [0.0]
def api(params, tries=7):
    p = {'format':'json','formatversion':'2', **params}; err = ''
    for i in range(tries):
        wait = 2.6 - (time.time() - LAST[0])
        if wait > 0: time.sleep(wait)
        try:
            LAST[0] = time.time(); r = S.get(API, params=p, timeout=40)
            if r.status_code == 429:
                ra = r.headers.get('Retry-After'); d = float(ra) if ra and ra.replace('.','',1).isdigit() else min(45.0, 10.0*(i+1))
                err = 'HTTP 429'; time.sleep(d); continue
            if r.status_code != 200: raise RuntimeError('HTTP %s' % r.status_code)
            return r.json()
        except Exception as e:
            err = str(e)[:100]; time.sleep(min(20.0, 3.0*(i+1)))
    print('   api failed', str(params)[:80], err, flush=True); return None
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
def file_search(q, limit=18):
    j = api({'action':'query','generator':'search','gsrsearch':q,'gsrnamespace':'6','gsrlimit':str(limit),'prop':'imageinfo','iiprop':'url|size|mime|extmetadata|sha1','iiurlwidth':'1600'})
    return mk(j['query']['pages'] if j and j.get('query') else [])
def cat_members(cat, limit=50):
    j = api({'action':'query','generator':'categorymembers','gcmtitle':'Category:'+cat,'gcmtype':'file','gcmlimit':str(limit),'prop':'imageinfo','iiprop':'url|size|mime|extmetadata|sha1','iiurlwidth':'1600'})
    return mk(j['query']['pages'] if j and j.get('query') else [])
BAD = re.compile(r'hotel|宾馆|饭店|酒店|山庄|商店|商铺|restaurant|shop|[^a-z]inn[^a-z]|hostel|market|supermarket|toilet|厕所|停车|ticket office|售票|stamp|seal|logo|map|locator|diagram|plan|chart|icon|flag|drawing|painting|scroll|poster|screenshot', re.I)
only = sys.argv[1:] or None
for sid, name, city, queries, cats in STATIONS:
    if only and sid not in only: continue
    by = {}
    def add(rs, src):
        for r in rs:
            if r['pageid'] and r['pageid'] not in by: by[r['pageid']] = {**r, 'foundBy': src}
    for q in queries[:2]:
        add(file_search(q), 'search:'+q)
    used_cats = []
    for c in cats[:2]:
        rs = cat_members(c)
        if rs: used_cats.append({'category': c, 'files': len(rs)}); add(rs, 'category:'+c)
    cands = [r for r in by.values() if r['mime'] == 'image/jpeg' and (r['width'] or 0) >= 1000 and (r['height'] or 0) >= 650 and not BAD.search(r['title'])]
    def score(r):
        t = (r['title'] + ' ' + (r['description'] or '') + ' ' + (r['categories'] or '')).lower(); sc = 0
        for q in queries:
            if q.lower() in t: sc += 8
            for tk in q.lower().split():
                if len(tk) > 2 and tk in t: sc += 2
        if r['width'] >= 2400: sc += 2
        if r['width'] >= 4000: sc += 1
        if r['width'] >= r['height']: sc += 1
        if re.search(r'panoramio|flickr|gary todd|worldhistorypics', t): sc += 1
        return sc
    cands.sort(key=lambda r: (-score(r), -(r['width'] or 0)))
    doc = {'id': sid, 'name': name, 'city': city, 'queries': queries, 'categoriesTried': used_cats, 'candidateCount': len(cands), 'candidates': cands}
    json.dump(doc, open(os.path.join(OUT, sid + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('== %s %s : %d candidates; cats=%s' % (sid, name, len(cands), [u['category'] for u in used_cats]), flush=True)
    for i, c in enumerate(cands[:8]):
        print('  [%d] %s | %dx%d | %.1fMB | %s | %s | %s' % (i, c['title'], c['width'] or 0, c['height'] or 0, (c['size'] or 0)/1048576, c['licenseShort'], c['artist'][:30], (c['description'] or '')[:70]), flush=True)
print('ALL DONE', flush=True)
