# -*- coding: utf-8 -*-
"""Gather Commons-backed candidate JPEGs per station via Wikipedia article images + Commons category members
(Commons full-text search returned cirrussearch-too-busy for this network), fetch license metadata + 1600px thumbs."""
import os, sys, json, time, re, hashlib, urllib.request, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'research'); CAND = os.path.join(ROOT, 'photos', 'candidates'); os.makedirs(CAND, exist_ok=True)
UA = 'HainanTravelMapResearch/1.0 (local research; single-file travel map)'
SRC = {
 'yalongwan': (['Yalong Bay','Yalongwan'], [('en','Yalong Bay'),('zh','亚龙湾')]),
 'tianyahaijiao': (['Tianya Haijiao','Tianya Haijiao Scenic Area'], [('en','Tianya Haijiao'),('zh','天涯海角')]),
 'nanshan': (['Nanshan Temple (Sanya)','Nanshan Cultural Tourism Zone'], [('en','Nanshan Temple (Sanya)'),('zh','南山寺 (三亚)')]),
 'wuzhizhou': (['Wuzhizhou Island','Wuzhizhou'], [('en','Wuzhizhou Island'),('zh','蜈支洲岛')]),
 'fenjiezhou': (['Fenjiezhou Island','Fenjiezhou'], [('zh','分界洲'),('en','Fenjie Island')]),
 'daxiaodongtian': (['Daxiaodongtian','Nanshan Daxiaodongtian'], [('zh','大小洞天')]),
 'binglanggu': (['Binglanggu','Binglang Valley'], [('zh','槟榔谷黎苗文化旅游区')]),
 'yanoda': (['Yanoda','Yanoda Rainforest'], [('zh','呀诺达雨林文化旅游区')]),
 'qiloul': (['Haikou Qilou Old Street','Qilou Old Street Haikou','Zhongshan Road Haikou'], [('zh','海口骑楼老街'),('en','Qilou')]),
 'leiqiong': (['Haikou Volcanic Cluster','Leiqiong Geopark','Ma\'anling'], [('zh','雷琼世界地质公园'),('zh','海口石山火山群国家地质公园'),('en','Haikou Volcanic Cluster National Geopark')]),
 'dongzhaigang': (['Dongzhaigang','Dongzhai Port'], [('zh','海南东寨港国家级自然保护区'),('en','Dongzhaigang')]),
 'dongjiao': (['Dongjiao Coconut Forest','Dongjiao Yelin','Dongjiao'], [('zh','东郊椰林'),('en','Dongjiao, Wenchang')]),
 'yudaitan': (['Yudai Beach','Boao'], [('zh','玉带滩'),('en','Boao')]),
 'wuzhishan': (['Wuzhishan','Mount Wuzhi'], [('zh','五指山 (海南)'),('en','Mount Wuzhi')]),
 'qixianling': (['Qixianling','Qixian Mountain'], [('zh','七仙岭温泉国家森林公园')]),
 'dongpo': (['Dongpo Academy','Dongpo Shuyuan'], [('zh','东坡书院')]),
 'shihua': (['Shihua Cave','Shihua Water Cave'], [('zh','石花水洞')]),
 'tongguling': (['Tongguling','Tonggu Ling'], [('zh','铜鼓岭')]),
 'nanwan': (['Nanwan Monkey Island'], [('zh','南湾猴岛'),('en','Nanwan Monkey Island')]),
 'xinglong': (['Xinglong Tropical Botanical Garden','Xinglong Botanical Garden'], [('zh','兴隆热带植物园')]),
}
def api(host, params):
    p = dict(params); p['format'] = 'json'
    u = 'https://%s/w/api.php?%s' % (host, urllib.parse.urlencode(p))
    last = None
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=20) as r: return json.loads(r.read().decode('utf-8'))
        except Exception as e: last = e; time.sleep(0.8 * (k + 1))
    return {'error': str(last)}
def shtml(s): return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s or '')).strip()
BAD = re.compile(r'logo|icon|flag|map|chart|commons-|symbol|satellite|locator|position|edit-|wiki|disambig|banner|seal', re.I)
def collect(cats, wiki):
    titles = []
    def add(t):
        if t and t.lower().endswith(('.jpg','.jpeg')) and t not in titles and not BAD.search(t): titles.append(t)
    for lang, title in wiki:
        j = api(lang + '.wikipedia.org', {'action':'query','titles':title,'prop':'pageimages|images','piprop':'name','imlimit':'60','redirects':'1'})
        for pg in ((j.get('query') or {}).get('pages') or {}).values():
            if pg.get('pageimage'): add('File:' + pg['pageimage'])
        for pg in ((j.get('query') or {}).get('pages') or {}).values():
            for im in pg.get('images', []): add(im.get('title'))
        time.sleep(0.25)
    for c in cats:
        j = api('commons.wikimedia.org', {'action':'query','generator':'categorymembers','gcmtitle':'Category:'+c,'gcmtype':'file','gcmlimit':'20','prop':'imageinfo','iiprop':'mime|size'})
        pages = sorted(((j.get('query') or {}).get('pages') or {}).values(), key=lambda p: p.get('index', 99))
        for pg in pages:
            ii = (pg.get('imageinfo') or [{}])[0]
            if ii.get('mime') == 'image/jpeg' and (ii.get('width') or 0) >= 800: add(pg.get('title'))
        time.sleep(0.25)
    return titles
def imageinfo(titles):
    out = []
    for i in range(0, len(titles), 15):
        j = api('commons.wikimedia.org', {'action':'query','titles':'|'.join(titles[i:i+15]),'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1600'})
        for pg in ((j.get('query') or {}).get('pages') or {}).values():
            ii = (pg.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
            g = lambda k: shtml((em.get(k) or {}).get('value', ''))
            if ii.get('mime') != 'image/jpeg' or (ii.get('width') or 0) < 800: continue
            out.append({'title': pg.get('title'), 'width': ii.get('width'), 'height': ii.get('height'), 'url': ii.get('url'), 'thumburl': ii.get('thumburl'),
                        'thumbwidth': ii.get('thumbwidth'), 'thumbheight': ii.get('thumbheight'), 'descriptionurl': ii.get('descriptionurl'),
                        'artist': g('Artist'), 'license': g('LicenseShortName'), 'licenseUrl': g('LicenseUrl'), 'usageTerms': g('UsageTerms'),
                        'credit': g('Credit'), 'description': g('ImageDescription')[:300], 'date': g('DateTimeOriginal')})
        time.sleep(0.3)
    order = {t: i for i, t in enumerate(titles)}
    out.sort(key=lambda x: order.get(x['title'], 999)); return out
def download(url, fp):
    last = None
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r: b = r.read()
            if b[:2] != b'\xff\xd8': raise ValueError('not jpeg')
            open(fp, 'wb').write(b); return b
        except Exception as e: last = e; time.sleep(1.5 * (k + 1))
    raise RuntimeError('download failed: %s' % str(last)[:100])
fp_json = os.path.join(RES, 'photo_candidates.json')
allc = json.load(open(fp_json, encoding='utf-8')) if os.path.exists(fp_json) else {}
which = sys.argv[1:] if len(sys.argv) > 1 else list(SRC)
for sid in which:
    if sid in allc and sum(1 for c in allc[sid].get('candidates', []) if c.get('local')) >= 2: print(sid, 'cached'); continue
    cats, wiki = SRC[sid]
    titles = collect(cats, wiki)
    cands = imageinfo(titles)[:6] if titles else []
    rec = {'catsTried': cats, 'wikiTried': wiki, 'titlesPool': len(titles), 'candidates': cands}
    for k, c in enumerate(cands[:3]):
        fp = os.path.join(CAND, '%s_%d.jpg' % (sid, k))
        try:
            if not os.path.exists(fp): download(c['thumburl'], fp)
            from PIL import Image
            im = Image.open(fp); im.load(); c['local'] = 'photos/candidates/%s_%d.jpg' % (sid, k)
            c['localSha256'] = hashlib.sha256(open(fp, 'rb').read()).hexdigest(); c['localSize'] = list(im.size); c['bytes'] = os.path.getsize(fp)
        except Exception as e: c['localError'] = str(e)[:120]
        time.sleep(0.2)
    allc[sid] = rec
    json.dump(allc, open(fp_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    n_ok = sum(1 for c in cands[:3] if c.get('local'))
    print('%-14s pool=%-3d hits=%-2d dl=%d | %s' % (sid, len(titles), len(cands), n_ok, ' ; '.join((c['title'] or '')[5:38] for c in cands[:3])), flush=True)
