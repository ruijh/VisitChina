# -*- coding: utf-8 -*-
"""Fallback candidate collection: Wikipedia search -> article images; Wikidata P18/P373 -> Commons files/categories."""
import os, sys, json, time, re, hashlib, urllib.request, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'research'); CAND = os.path.join(ROOT, 'photos', 'candidates'); os.makedirs(CAND, exist_ok=True)
UA = 'HainanTravelMapResearch/1.0 (local research; single-file travel map)'
NAMES = {'binglanggu':('槟榔谷','Binglanggu'),'qiloul':('海口骑楼老街','Haikou Qilou Old Street'),'leiqiong':('雷琼世界地质公园','Haikou Volcanic Cluster'),'dongzhaigang':('东寨港','Dongzhaigang'),'dongjiao':('东郊椰林','Dongjiao'),'yudaitan':('玉带滩','Yudai Beach'),'wuzhishan':('五指山','Wuzhishan'),'dongpo':('东坡书院','Dongpo Academy'),'shihua':('石花水洞','Shihua Cave'),'tongguling':('铜鼓岭','Tongguling'),'nanwan':('南湾猴岛','Nanwan Monkey Island'),'xinglong':('兴隆热带植物园','Xinglong Tropical Botanical Garden')}
def api(host, params):
    p = dict(params); p['format'] = 'json'; u = 'https://%s/w/api.php?%s' % (host, urllib.parse.urlencode(p))
    err = None
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=20) as r: return json.loads(r.read().decode('utf-8'))
        except Exception as e:
            err = e; time.sleep(6.0 * (k + 1) if '429' in str(e) else 1.0 * (k + 1))
    return {'error': str(err)}
def shtml(s): return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s or '')).strip()
BAD = re.compile(r'logo|icon|flag|map|chart|commons-|symbol|satellite|locator|position|edit-|wiki|disambig|banner|seal', re.I)
def add(t, lst):
    if t and t.lower().endswith(('.jpg','.jpeg')) and t not in lst and not BAD.search(t): lst.append(t if t.startswith('File:') else 'File:' + t)
def wiki_titles(lang, q, lst, limit=5):
    j = api(lang + '.wikipedia.org', {'action':'query','list':'search','srsearch':q,'srlimit':str(limit)})
    for h in ((j.get('query') or {}).get('search') or []): print('   search', lang, h['title'], flush=True)
    for h in ((j.get('query') or {}).get('search') or [])[:limit]:
        j2 = api(lang + '.wikipedia.org', {'action':'query','titles':h['title'],'prop':'pageimages|images','piprop':'name','imlimit':'50','redirects':'1'})
        for pg in ((j2.get('query') or {}).get('pages') or {}).values():
            if pg.get('pageimage'): add(pg['pageimage'] if pg['pageimage'].startswith('File:') else 'File:' + pg['pageimage'], lst)
            for im in pg.get('images', []): add(im.get('title'), lst)
        time.sleep(0.2)
def wikidata(q, lst, cats):
    j = api('www.wikidata.org', {'action':'wbsearchentities','search':q,'language':'zh','uselang':'zh','limit':'5'})
    ids = [x['id'] for x in (j.get('search') or [])]
    if not ids: return
    j2 = api('www.wikidata.org', {'action':'wbgetentities','ids':'|'.join(ids),'props':'claims|labels|descriptions','languages':'zh|en'})
    for eid, e in (j2.get('entities') or {}).items():
        desc = ' '.join((e.get('descriptions') or {}).get(l, {}).get('value', '') for l in ('zh', 'en'))
        cl = e.get('claims') or {}
        p18 = [x['mainsnak'].get('datavalue', {}).get('value') for x in cl.get('P18', []) if x.get('mainsnak', {}).get('datavalue')]
        p373 = [x['mainsnak'].get('datavalue', {}).get('value') for x in cl.get('P373', []) if x.get('mainsnak', {}).get('datavalue')]
        print('   wd', eid, desc[:40], 'P18', len(p18), 'P373', p373, flush=True)
        for f in p18: add(f, lst)
        for c in p373: cats.append(c)
def imageinfo(titles, howmany=6):
    out = []
    for i in range(0, len(titles), 15):
        j = api('commons.wikimedia.org', {'action':'query','titles':'|'.join(titles[i:i+15]),'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
        for pg in ((j.get('query') or {}).get('pages') or {}).values():
            ii = (pg.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
            g = lambda k: shtml((em.get(k) or {}).get('value', ''))
            if ii.get('mime') != 'image/jpeg' or (ii.get('width') or 0) < 800: continue
            out.append({'title': pg.get('title'), 'width': ii.get('width'), 'height': ii.get('height'), 'url': ii.get('url'), 'thumburl': ii.get('thumburl'), 'thumbwidth': ii.get('thumbwidth'), 'thumbheight': ii.get('thumbheight'), 'descriptionurl': ii.get('descriptionurl'), 'artist': g('Artist'), 'license': g('LicenseShortName'), 'licenseUrl': g('LicenseUrl'), 'usageTerms': g('UsageTerms'), 'credit': g('Credit'), 'description': g('ImageDescription')[:300], 'date': g('DateTimeOriginal')})
        time.sleep(0.25)
    order = {t: i for i, t in enumerate(titles)}; out.sort(key=lambda x: order.get(x['title'], 999)); return out[:howmany]
def download(url, fp):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=50) as r: b = r.read()
            if b[:2] != b'\xff\xd8': raise ValueError('not jpeg')
            open(fp, 'wb').write(b); return
        except Exception as e: err = e; time.sleep(1.2)
    raise RuntimeError(str(err)[:90])
fp_json = os.path.join(RES, 'photo_candidates.json'); allc = json.load(open(fp_json, encoding='utf-8'))
for sid in sys.argv[1:]:
    name_zh, name_en = NAMES[sid]; titles = []; cats = []
    print('==', sid, name_zh, name_en, flush=True)
    wiki_titles('zh', name_zh, titles); wiki_titles('en', name_en, titles); wikidata(name_zh, titles, cats)
    for c in cats[:2]:
        j = api('commons.wikimedia.org', {'action':'query','generator':'categorymembers','gcmtitle':'Category:'+c,'gcmtype':'file','gcmlimit':'20','prop':'imageinfo','iiprop':'mime|size'})
        pgs = sorted(((j.get('query') or {}).get('pages') or {}).values(), key=lambda p: p.get('index', 99))
        for pg in pgs:
            ii = (pg.get('imageinfo') or [{}])[0]
            if ii.get('mime') == 'image/jpeg' and (ii.get('width') or 0) >= 800: add(pg.get('title'), titles)
        time.sleep(0.25)
    cands = imageinfo(titles) if titles else []
    for k, c in enumerate(cands[:3]):
        fp = os.path.join(CAND, '%s_%d.jpg' % (sid, k))
        try:
            download(c['thumburl'], fp); from PIL import Image
            im = Image.open(fp); im.load(); c['local'] = 'photos/candidates/%s_%d.jpg' % (sid, k); c['localSha256'] = hashlib.sha256(open(fp, 'rb').read()).hexdigest(); c['localSize'] = list(im.size); c['bytes'] = os.path.getsize(fp)
        except Exception as e: c['localError'] = str(e)[:120]
    allc[sid] = {'fallback': True, 'titlesPool': len(titles), 'catsTried': cats, 'candidates': cands}
    json.dump(allc, open(fp_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('RESULT %-14s pool=%d hits=%d dl=%d | %s' % (sid, len(titles), len(cands), sum(1 for c in cands if c.get('local')), ' ; '.join((c['title'] or '')[5:40] for c in cands[:3])), flush=True)
