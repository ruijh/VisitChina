# -*- coding: utf-8 -*-
"""Robust coordinate lookup: zh/en Wikipedia coordinates API + Nominatim (countrycodes=cn, Shaanxi viewbox). Caches per station."""
import os, json, time, datetime
import requests
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'research', 'raw'); os.makedirs(RAW, exist_ok=True)
CACHE = os.path.join(RAW, 'coords-cache.json')
UA = {'User-Agent': 'shaanxi-guide-research/1.0 (offline travel-map study)'}
ST = [
 ('terracotta-army', ['秦始皇兵马俑','兵马俑'], ['Terracotta Army'], ['秦始皇兵马俑博物馆']),
 ('giant-wild-goose-pagoda', ['大雁塔'], ['Giant Wild Goose Pagoda'], ['大雁塔 西安']),
 ('small-wild-goose-pagoda', ['小雁塔'], ['Small Wild Goose Pagoda'], ['小雁塔 西安']),
 ('xian-city-wall', ['西安城墙'], ['Fortifications of Xi\'an'], ['永宁门 西安','西安城墙']),
 ('huaqing-palace', ['华清宫','华清池'], ['Huaqing Pool'], ['华清宫 临潼']),
 ('shaanxi-history-museum', ['陕西历史博物馆'], ['Shaanxi History Museum'], ['陕西历史博物馆 西安']),
 ('daming-palace', ['大明宫'], ['Daming Palace'], ['大明宫国家遗址公园']),
 ('weiyang-palace', ['未央宫','汉长安城'], ['Weiyang Palace'], ['未央宫前殿遗址','汉长安城未央宫遗址']),
 ('mount-hua', ['华山'], ['Mount Hua'], ['华山风景名胜区','华山 华阴']),
 ('mount-taibai', ['太白山'], ['Mount Taibai'], ['太白山 眉县','太白山国家森林公园']),
 ('famen-temple', ['法门寺'], ['Famen Temple'], ['法门寺 扶风']),
 ('qianling', ['乾陵'], ['Qianling Mausoleum'], ['乾陵 乾县']),
 ('maoling', ['茂陵'], ['Maoling'], ['茂陵 兴平']),
 ('yellow-emperor-mausoleum', ['黄帝陵'], ['Mausoleum of the Yellow Emperor'], ['黄帝陵 黄陵县']),
 ('hukou-waterfall', ['壶口瀑布'], ['Hukou Waterfall'], ['壶口瀑布 宜川']),
 ('baota-mountain', ['宝塔山'], ['Baota Mountain','Pagoda Hill'], ['宝塔山 延安']),
 ('yangjialing', ['杨家岭'], ['Yangjialing'], ['杨家岭革命旧址 延安']),
 ('qingmuchuan', ['青木川古镇','青木川'], ['Qingmuchuan'], ['青木川古镇 宁强']),
 ('zhenbeitai', ['镇北台'], ['Zhenbeitai'], ['镇北台 榆林']),
 ('jinsi-gorge', ['金丝峡','金丝大峡谷'], ['Jinsi Gorge','Jinsi Grand Canyon'], ['金丝峡 商南']),
]
def jget(url, params, tries=3):
    last = ''
    for i in range(tries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=25)
            if r.status_code == 200:
                return r.json(), r.url, ''
            last = 'http %d' % r.status_code
        except Exception as e:
            last = repr(e)[:100]
        time.sleep(1.5 * (i + 1))
    return None, '', last
def wiki(lang, title):
    j, url, err = jget('https://%s.wikipedia.org/w/api.php' % lang, {'action':'query','prop':'coordinates|info','titles':title,'redirects':1,'format':'json','colimit':'max','inprop':'url'})
    out = {'title': title, 'url': url, 'error': err}
    if not j: return out
    for pid, pg in j.get('query',{}).get('pages',{}).items():
        out['resolved'] = pg.get('title'); out['missing'] = ('missing' in pg)
        out['coords'] = [{'lat':c.get('lat'),'lon':c.get('lon'),'primary':c.get('primary',''),'type':c.get('type',''),'name':c.get('name','')} for c in (pg.get('coordinates') or [])]
        out['fullurl'] = pg.get('fullurl','')
    return out
def nominatim(q):
    j, url, err = jget('https://nominatim.openstreetmap.org/search', {'q':q,'format':'jsonv2','limit':4,'accept-language':'zh-CN,zh,en','countrycodes':'cn','viewbox':'105.2,39.8,111.5,31.5'})
    res = []
    for x in (j or [])[:4]:
        res.append({'lat':x.get('lat'),'lon':x.get('lon'),'category':x.get('category'),'type':x.get('type'),'name':x.get('name'),'display':x.get('display_name','')[:150],'osm':'https://www.openstreetmap.org/%s/%s' % (x.get('osm_type',''), x.get('osm_id',''))})
    return {'q':q,'url':url,'error':err,'results':res}
cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
for sid, zt, et, nq in ST:
    if sid in cache: continue
    e = {'zh': [], 'en': [], 'nominatim': []}
    for t in zt:
        w = wiki('zh', t); e['zh'].append(w); time.sleep(0.4)
        if w.get('coords'): break
    for t in et:
        w = wiki('en', t); e['en'].append(w); time.sleep(0.4)
        if w.get('coords'): break
    for q in nq:
        n = nominatim(q); e['nominatim'].append(n); time.sleep(1.1)
        if n['results']: break
    cache[sid] = e
    json.dump(cache, open(CACHE,'w',encoding='utf-8'), ensure_ascii=False, indent=1)
    def fmt(w):
        c = (w.get('coords') or [{}])[0]
        return ('%.5f,%.5f' % (c['lat'], c['lon'])) if c.get('lat') is not None else ('ERR:'+w.get('error','-'))
    n0 = (e['nominatim'][0]['results'] or [{}])[0] if e['nominatim'] else {}
    print(sid, '| zh', fmt(e['zh'][-1]) if e['zh'] else '-', '| en', fmt(e['en'][-1]) if e['en'] else '-', '| osm', (('%.5f,%.5f' % (float(n0['lat']), float(n0['lon']))) if n0.get('lat') else '-'), n0.get('category',''), n0.get('type',''), (n0.get('name') or '')[:18], flush=True)
print('DONE stations', len(cache))
