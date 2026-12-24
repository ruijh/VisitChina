# -*- coding: utf-8 -*-
"""Geocode representative WGS84 points for Henan stations via OpenStreetMap Nominatim (bounded to Henan viewbox)."""
import os, json, time, sys, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'nominatim'); os.makedirs(OUT, exist_ok=True)
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (one-off geographic research; contact local)'})
QUERIES = {
 'longmen-shiku': '\u9f99\u95e8\u77f3\u7a9f', 'shaolin-si': '\u5d69\u5c71\u5c11\u6797\u5bfa', 'laojunshan': '\u8001\u541b\u5c71 \u683e\u5ddd', 'yuntaishan': '\u4e91\u53f0\u5c71 \u4fee\u6b66',
 'yinxu': '\u6bb7\u589f', 'baimasi': '\u767d\u9a6c\u5bfa \u6d1b\u9633', 'henan-museum': '\u6cb3\u5357\u535a\u7269\u9662', 'qingming-shangheyuan': '\u6e05\u660e\u4e0a\u6cb3\u56ed',
 'kaifengfu': '\u5f00\u5c01\u5e9c', 'daxiangguosi': '\u5927\u76f8\u56fd\u5bfa', 'taihang-daxiagu': '\u592a\u884c\u5927\u5ce1\u8c37 \u6797\u5dde', 'hongqi-qu': '\u7ea2\u65d7\u6e20 \u6797\u5dde',
 'longtan-daxiagu': '\u9f99\u6f6d\u5927\u5ce1\u8c37 \u65b0\u5b89', 'yaoshan': '\u5c27\u5c71 \u9c81\u5c71', 'shennongshan': '\u795e\u519c\u5c71 \u6c81\u9633', 'mangdangshan': '\u8292\u7800\u5c71 \u6c38\u57ce',
 'chayashan': '\u5d56\u5c48\u5c71 \u9042\u5e73', 'jigongshan': '\u9e21\u516c\u5c71 \u4fe1\u9633', 'wangwushan': '\u738b\u5c4b\u5c71 \u6d4e\u6e90', 'hangu-guan': '\u51fd\u8c37\u5173 \u7075\u5b9d',
 'guanlin': '\u5173\u6797 \u6d1b\u9633', 'zhongyuemiao': '\u4e2d\u5cb3\u5e99 \u767b\u5c01', 'songyang-shuyuan': '\u5d69\u9633\u4e66\u9662', 'songyuesita': '\u5d69\u5cb3\u5bfa\u5854', 'gaocheng': '\u767b\u5c01\u89c2\u661f\u53f0',
 'erlitou': '\u4e8c\u91cc\u5934\u590f\u90fd\u9057\u5740\u535a\u7269\u9986', 'yingtianmen': '\u5e94\u5929\u95e8 \u6d1b\u9633', 'iron-pagoda': '\u5f00\u5c01\u94c1\u5854', 'dragon-pavilion': '\u9f99\u4ead \u5f00\u5c01', 'spring-temple-buddha': '\u4e2d\u539f\u5927\u4f5b',
 'guoliang': '\u90ed\u4eae\u6751', 'wanxianshan': '\u4e07\u4ed9\u5c71', 'baligou': '\u516b\u91cc\u6c9f \u65b0\u4e61', 'baiyunshan': '\u767d\u4e91\u5c71 \u5d69\u53bf', 'nanwanhu': '\u5357\u6e7e\u6e56 \u4fe1\u9633',
 'jingziguan': '\u8346\u7d2b\u5173\u9547', 'neixiang': '\u5185\u4e61\u53bf\u8859', 'wuhouci': '\u5367\u9f99\u5c97 \u5357\u9633', 'shanshangan': '\u5c71\u9655\u7518\u4f1a\u9986 \u5f00\u5c01', 'taihaoling': '\u592a\u660a\u9675',
 'bigansi': '\u6bd4\u5e72\u5e99 \u6c72\u53bf', 'erqi': '\u4e8c\u4e03\u7eaa\u5ff5\u5854 \u90d1\u5dde', 'luoyang-museum': '\u6d1b\u9633\u535a\u7269\u9986', 'caocaogaoling': '\u66f9\u64cd\u9ad8\u9675', 'songling': '\u5b8b\u9675 \u5de9\u4e49',
 'lijingmen': '\u4e3d\u666f\u95e8 \u6d1b\u9633'
}
SUM = os.path.join(OUT, '_coords-summary.json'); summ = json.load(open(SUM, encoding='utf-8')) if os.path.exists(SUM) else {}
only = sys.argv[1:] or None
for sid, q in QUERIES.items():
    if only and sid not in only: continue
    if only is None and sid in summ and summ[sid].get('ok'): continue
    rec = {'id': sid, 'query': q, 'ok': False}
    for i in range(3):
        try:
            r = S.get('https://nominatim.openstreetmap.org/search', params={'q': q, 'format':'jsonv2', 'limit':'4', 'countrycodes':'cn', 'accept-language':'zh-CN', 'viewbox':'110.0,36.8,117.0,31.0', 'bounded':'1', 'addressdetails':'1', 'extratags':'1'}, timeout=30)
            if r.status_code != 200: raise RuntimeError('HTTP %s' % r.status_code)
            arr = r.json(); rec['ok'] = True; rec['results'] = [{k: x.get(k) for k in ('place_id','lat','lon','category','type','osm_type','osm_id','display_name','name','addresstype','boundingbox')} for x in arr]
            rec['fetchedAt'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()); rec['source'] = 'OpenStreetMap Nominatim /search (WGS84)'
            json.dump(arr, open(os.path.join(OUT, sid + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); break
        except Exception as e:
            rec['error'] = '%s %s' % (type(e).__name__, str(e)[:80]); time.sleep(2.0*(i+1))
    summ[sid] = rec; json.dump(summ, open(SUM, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if rec.get('results'):
        t = rec['results'][0]; print('%-22s %10.5f %10.5f  %-28s %s' % (sid, float(t['lon']), float(t['lat']), (str(t.get('category')) + '/' + str(t.get('type')))[:28], (t.get('display_name') or '')[:60]))
        for alt in rec['results'][1:3]: print('      alt: %10.5f %10.5f %-24s %s' % (float(alt['lon']), float(alt['lat']), (str(alt.get('category')) + '/' + str(alt.get('type')))[:24], (alt.get('display_name') or '')[:60]))
    else: print('%-22s MISS %s' % (sid, rec.get('error')))
    time.sleep(1.15)
print('DONE', len([1 for v in summ.values() if v.get('ok')]), '/', len(summ))
