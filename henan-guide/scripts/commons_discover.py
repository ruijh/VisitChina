# -*- coding: utf-8 -*-
"""Commons availability discovery for alternative Henan attractions (file search + category members, rate limited)."""
import os, json, time, re, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'commons-discovery.json'); LOG = os.path.join(ROOT, 'data', 'research', 'commons-discovery.log')
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (independent photo audit)'})
API='https://commons.wikimedia.org/w/api.php'; LAST=[0.0]
def log(s):
    print(s, flush=True); open(LOG, 'a', encoding='utf-8').write(s + '\n')
def api(params, tries=6):
    for i in range(tries):
        w = 2.6 - (time.time() - LAST[0])
        if w > 0: time.sleep(w)
        LAST[0] = time.time()
        try:
            r = S.get(API, params={'format':'json','formatversion':'2',**params}, timeout=35)
            if r.status_code == 429:
                time.sleep(min(40, 8.0*(i+1))); continue
            if r.status_code != 200: raise RuntimeError('HTTP %s' % r.status_code)
            return r.json()
        except Exception as e:
            time.sleep(4.0*(i+1))
    return None
def strip(s):
    s = re.sub(r'<[^>]*>', ' ', str(s or '')); return re.sub(r'\s+', ' ', s).strip()
def files(pages):
    out = []
    for p in pages or []:
        ii = (p.get('imageinfo') or [{}])[0]; em = ii.get('extmetadata') or {}
        out.append({'title': p.get('title'), 'w': ii.get('width') or 0, 'h': ii.get('height') or 0, 'mime': ii.get('mime'), 'lic': strip((em.get('LicenseShortName') or {}).get('value')), 'artist': strip((em.get('Artist') or {}).get('value'))[:60], 'desc': strip((em.get('ImageDescription') or {}).get('value'))[:120],
                    'url': ii.get('url'), 'descriptionurl': ii.get('descriptionurl'), 'thumburl': ii.get('thumburl')})
    return out
TERMS = [('guanlin','Guanlin'),('zhongyuemiao','Zhongyue Temple'),('songyang','Songyang Academy'),('songyue','Songyue Pagoda'),('gaocheng','Gaocheng Astronomical Observatory'),('yingtianmen','Yingtianmen'),('iron-pagoda','Iron Pagoda Kaifeng'),('dragon-pavilion','Dragon Pavilion Kaifeng'),('spring-buddha','Spring Temple Buddha'),('guoliang','Guoliang'),('wanxianshan','Wanxian Mountain'),('baligou','Baligou'),('baiyunshan','Baiyun Mountain Henan Luoyang'),('nanwanhu','Nanwan Lake Xinyang'),('jingziguan','Jingziguan'),('neixiang','Neixiang County Government'),('wuhouci','Wolong Gang Nanyang'),('shanshangan','Shanshan Gan Guild Hall'),('taihaoling','Taihao Mausoleum'),('bigansi','Bigan Temple'),('erqi','Erqi Memorial Tower'),('luoyang-museum','Luoyang Museum'),('caocaogaoling','Cao Cao Mausoleum'),('songling','Song Tombs Gongyi'),('erlitou','Erlitou'),('hangu','Hangu Pass'),('hongqi','Hongqi Canal Linzhou'),('yaoshan','Yaoshan Henan'),('shennong','Shennong Mountain Henan'),('mangdang','Mangdang Mountain'),('chaya','Chaya Mountain'),('jigong','Jigong Mountain'),('henanmuseum','Henan Museum Zhengzhou')]
res = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
log('START discovery %d terms' % len(TERMS))
for sid, term in TERMS:
    if sid in res: continue
    cand = {}
    j = api({'action':'query','generator':'search','gsrsearch':term,'gsrnamespace':'6','gsrlimit':'12','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1200'})
    fs = files((j or {}).get('query',{}).get('pages',[]) if j else [])
    j2 = api({'action':'query','generator':'categorymembers','gcmtitle':'Category:'+term,'gcmtype':'file','gcmlimit':'40','prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':'1200'})
    cs = files((j2 or {}).get('query',{}).get('pages',[]) if j2 else [])
    ok = [x for x in (fs + cs) if x['mime'] == 'image/jpeg' and x['w'] >= 1000 and x['h'] >= 650]
    seen = set(); top = []
    for x in sorted(ok, key=lambda x: -x['w']):
        if x['title'] in seen: continue
        seen.add(x['title']); top.append(x)
    res[sid] = {'term': term, 'fileSearchRaw': len(fs), 'categoryRaw': len(cs), 'qualifiedJpeg': len(top), 'top': top[:6]}
    json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    log('%-16s %-28s qual=%d raw=%d/%d :: %s' % (sid, term, len(top), len(fs), len(cs), ' || '.join('%s [%dx%d %s]' % (x['title'][:60], x['w'], x['h'], x['lic']) for x in top[:3])[:260]))
log('DISCOVERY DONE')
