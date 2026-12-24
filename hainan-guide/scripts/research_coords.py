# -*- coding: utf-8 -*-
"""Research 20 Hainan stations: Nominatim search (bounded to Hainan Island) + zh.wikipedia page coords/intro evidence."""
import os, json, time, urllib.request, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'research'); os.makedirs(os.path.join(RES, 'nominatim'), exist_ok=True); os.makedirs(os.path.join(RES, 'wikipedia'), exist_ok=True)
UA = 'HainanTravelMapResearch/1.0 (independent local research)'
ST = [
 ('yalongwan','亚龙湾','亚龙湾','亚龙湾 三亚'),
 ('tianyahaijiao','天涯海角','天涯海角','天涯海角 三亚'),
 ('nanshan','南山文化旅游区','南山寺 (三亚)','南山文化旅游区 三亚'),
 ('wuzhizhou','蜈支洲岛','蜈支洲岛','蜈支洲岛 三亚'),
 ('fenjiezhou','分界洲岛','分界洲岛','分界洲岛 陵水'),
 ('daxiaodongtian','大小洞天','大小洞天','大小洞天 三亚'),
 ('binglanggu','槟榔谷黎苗文化旅游区','槟榔谷','槟榔谷 保亭'),
 ('yanoda','呀诺达雨林文化旅游区','呀诺达雨林文化旅游区','呀诺达雨林文化旅游区 保亭'),
 ('qiloul','海口骑楼老街','海口骑楼老街','骑楼老街 海口'),
 ('leiqiong','雷琼世界地质公园（海口园区）','雷琼世界地质公园','雷琼世界地质公园 海口'),
 ('dongzhaigang','东寨港红树林','东寨港','东寨港红树林 海口'),
 ('dongjiao','文昌东郊椰林','东郊椰林','东郊椰林 文昌'),
 ('yudaitan','博鳌玉带滩','玉带滩','玉带滩 博鳌'),
 ('wuzhishan','五指山','五指山 (海南)','五指山 海南'),
 ('qixianling','七仙岭','七仙岭','七仙岭 保亭'),
 ('dongpo','东坡书院','东坡书院','东坡书院 儋州'),
 ('shihua','石花水洞','石花水洞','石花水洞 儋州'),
 ('tongguling','铜鼓岭','铜鼓岭','铜鼓岭 文昌'),
 ('nanwan','南湾猴岛','南湾猴岛','南湾猴岛 陵水'),
 ('xinglong','兴隆热带植物园','兴隆热带植物园','兴隆热带植物园 万宁'),
]
def get(url, tries=3, timeout=30):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read().decode('utf-8'))
        except Exception as e:
            last = e; time.sleep(1.5 * (k + 1))
    return {'error': str(last)}
for sid, name, wiki, q in ST:
    # Nominatim
    nfp = os.path.join(RES, 'nominatim', sid + '.json')
    if os.path.exists(nfp) and os.path.getsize(nfp) > 10: nom = json.load(open(nfp, encoding='utf-8'))
    else:
        u = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode({'q': q, 'format': 'jsonv2', 'limit': 6, 'countrycodes': 'cn', 'viewbox': '108.3,20.4,111.4,17.9', 'bounded': 1, 'accept-language': 'zh-CN', 'addressdetails': 1})
        nom = get(u); nom = nom if isinstance(nom, list) else []
        json.dump({'query': q, 'url': u, 'results': nom}, open(nfp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); time.sleep(1.1)
    # Wikipedia
    wfp = os.path.join(RES, 'wikipedia', sid + '.json')
    if os.path.exists(wfp) and os.path.getsize(wfp) > 10: wj = json.load(open(wfp, encoding='utf-8'))
    else:
        wu = 'https://zh.wikipedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'prop': 'coordinates|extracts|pageprops', 'exintro': 1, 'explaintext': 1, 'exlimit': 1, 'redirects': 1, 'titles': wiki, 'format': 'json'})
        wj = get(wu)
        pages = (wj.get('query') or {}).get('pages') or {}
        missing = [p for p in pages.values() if 'missing' in p]
        if missing:
            su = 'https://zh.wikipedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'list': 'search', 'srsearch': name, 'srlimit': 1, 'format': 'json'})
            sj = get(su); hits = (sj.get('query') or {}).get('search') or []
            if hits:
                wu = 'https://zh.wikipedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'prop': 'coordinates|extracts|pageprops', 'exintro': 1, 'explaintext': 1, 'exlimit': 1, 'redirects': 1, 'titles': hits[0]['title'], 'format': 'json'})
                wj = get(wu)
        wj['_requestedTitle'] = wiki; wj['_url'] = wu
        json.dump(wj, open(wfp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    pg = next(iter(((wj.get('query') or {}).get('pages') or {}).values()), {})
    co = (pg.get('coordinates') or [{}])[0]
    top = nom[0] if nom else {}
    print('%-14s NOM %-34s %8s,%9s | WIKI %-16s %8s,%9s' % (sid, (top.get('display_name') or '')[:34], top.get('lat'), top.get('lon'), (pg.get('title') or 'NONE')[:16], co.get('lat'), co.get('lon')), flush=True)
