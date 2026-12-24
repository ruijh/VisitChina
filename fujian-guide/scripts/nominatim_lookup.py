# -*- coding: utf-8 -*-
import json, os, time, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUERIES = {
 'wuyi': ('天游峰 武夷山', 'Tianyou Peak, Wuyi Mountains'),
 'yongding_tulou': ('振成楼 永定 洪坑', 'Zhencheng Lou Hongkeng'),
 'nanjing_tianluokeng': ('田螺坑土楼群', 'Tianluokeng Tulou cluster'),
 'gulangyu': ('鼓浪屿', 'Gulangyu'),
 'sanfang_qixiang': ('三坊七巷 福州', 'Sanfang Qixiang Fuzhou'),
 'qingyuanshan': ('清源山 泉州', 'Mount Qingyuan Quanzhou'),
 'meizhoudao': ('湄洲妈祖祖庙', 'Meizhou Mazu Temple'),
 'taimushan': ('太姥山', 'Taimu Mountain'),
 'baishuiyang': ('白水洋 屏南', 'Baishuiyang Pingnan'),
 'dajinhu': ('大金湖 泰宁', 'Dajin Lake Taining'),
 'guanzhaishan': ('冠豸山 连城', 'Guanzhaishan Liancheng'),
 'gutian': ('古田会议会址 上杭', 'Gutian Congress Site'),
 'yunshuiyao': ('云水谣 南靖', 'Yunshuiyao Nanjing'),
 'chongwu': ('崇武古城 惠安', 'Chongwu Ancient City'),
 'dongshandao': ('风动石 东山岛', 'Dongshan Island Fujian'),
 'pingtan': ('平潭岛 龙王头', 'Pingtan Island'),
 'kaiyuan_temple': ('开元寺 泉州', 'Kaiyuan Temple Quanzhou'),
 'luoyangqiao': ('洛阳桥 泉州', 'Luoyang Bridge Quanzhou'),
 'jiulihu': ('九鲤湖 仙游', 'Jiuli Lake Xianyou'),
 'changting': ('店头街 长汀', 'Changting County Fujian'),
}
HD = {'User-Agent': 'FujianGuideGeoInput/1.0 (independent offline educational 3D map)'}
out = {}; path = os.path.join(ROOT, 'research', 'nominatim.json')
if os.path.exists(path): out = json.load(open(path, encoding='utf-8'))
for sid, qs in QUERIES.items():
    if sid in out and out[sid].get('hits'): print('skip', sid, flush=True); continue
    hits = []
    for q in qs:
        url = 'https://nominatim.openstreetmap.org/search?format=jsonv2&limit=3&accept-language=zh-CN&q=' + urllib.parse.quote(q)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HD), timeout=40) as r:
                arr = json.loads(r.read())
            for h in arr:
                hits.append({'query': q, 'name': h.get('display_name'), 'lat': float(h['lat']), 'lon': float(h['lon']), 'type': h.get('type'), 'category': h.get('category'), 'osm': h.get('osm_type', '') + '/' + str(h.get('osm_id', ''))})
            print(sid, q, len(arr), [(h['display_name'][:50], h['lat'], h['lon']) for h in arr[:2]], flush=True)
        except Exception as e:
            print('ERR', sid, q, repr(e), flush=True)
        time.sleep(1.3)
    out[sid] = {'queries': qs, 'hits': hits}
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('NOMINATIM DONE', len(out), flush=True)