# -*- coding: utf-8 -*-
import os, json, time, sys, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'nominatim')
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (one-off geographic research)'})
Q = {
 'shaolin-si': ['\u5c11\u6797\u5bfa'], 'yuntaishan': ['\u4e91\u53f0\u5c71\u98ce\u666f\u533a', '\u4e91\u53f0\u5c71 \u7ea2\u77f3\u5ce1'], 'taihang-daxiagu': ['\u592a\u884c\u5927\u5ce1\u8c37\u98ce\u666f\u533a', '\u6843\u82b1\u8c37 \u6797\u5dde'],
 'hongqi-qu': ['\u7ea2\u65d7\u6e20\u9752\u5e74\u6d1e', '\u7ea2\u65d7\u6e20\u7eaa\u5ff5\u9986'], 'longtan-daxiagu': ['\u9f99\u6f6d\u5927\u5ce1\u8c37 \u65b0\u5b89\u53bf'], 'yaoshan': ['\u5c27\u5c71\u98ce\u666f\u533a', '\u77f3\u4eba\u5c71'], 'shennongshan': ['\u795e\u519c\u5c71\u98ce\u666f\u533a', '\u795e\u519c\u5c71 \u6c81\u9633'],
 'mangdangshan': ['\u8292\u7800\u5c71\u65c5\u6e38\u533a', '\u8292\u7800\u5c71 \u6c38\u57ce'], 'chayashan': ['\u5d56\u5c48\u5c71', '\u5d56\u5c48\u5c71\u98ce\u666f\u533a'], 'jigongshan': ['\u9e21\u516c\u5c71\u98ce\u666f\u533a', '\u62a5\u6653\u5cf0'],
 'wangwushan': ['\u738b\u5c4b\u5c71\u98ce\u666f\u533a', '\u5929\u575b\u5cf0'], 'hangu-guan': ['\u51fd\u8c37\u5173\u666f\u533a', '\u51fd\u8c37\u5173\u5386\u53f2\u6587\u5316\u65c5\u6e38\u533a'], 'guanlin': ['\u5173\u6797\u5e99'], 'dragon-pavilion': ['\u9f99\u4ead\u516c\u56ed'],
 'nanwanhu': ['\u5357\u6e7e\u6e56\u98ce\u666f\u533a'], 'wuhouci': ['\u5357\u9633\u6b66\u4faf\u7960', '\u5367\u9f99\u5c97\u6b66\u4faf\u7960'], 'caocaogaoling': ['\u66f9\u64cd\u9ad8\u9675\u9057\u5740\u535a\u7269\u9986', '\u66f9\u64cd\u9ad8\u9675 \u5b89\u9633'], 'bigansi': ['\u6bd4\u5e72\u5e99 \u536b\u8f89'],
 'baligou': ['\u516b\u91cc\u6c9f\u98ce\u666f\u533a'], 'baiyunshan': ['\u767d\u4e91\u5c71\u98ce\u666f\u533a \u5d69\u53bf'], 'wanxianshan': ['\u4e07\u4ed9\u5c71\u98ce\u666f\u533a']
}
SUM = os.path.join(OUT, '_refine-summary.json'); summ = json.load(open(SUM, encoding='utf-8')) if os.path.exists(SUM) else {}
for sid, qs in Q.items():
    recs = []
    for q in qs:
        rec = {'query': q, 'results': []}
        for i in range(3):
            try:
                r = S.get('https://nominatim.openstreetmap.org/search', params={'q': q, 'format':'jsonv2', 'limit':'4', 'countrycodes':'cn', 'accept-language':'zh-CN', 'viewbox':'110.0,36.8,117.0,31.0', 'bounded':'1', 'addressdetails':'1'}, timeout=30)
                if r.status_code != 200: raise RuntimeError('HTTP %s' % r.status_code)
                arr = r.json(); rec['results'] = [{k: x.get(k) for k in ('place_id','lat','lon','category','type','osm_type','osm_id','display_name','name','addresstype')} for x in arr]; break
            except Exception as e:
                rec['error'] = '%s %s' % (type(e).__name__, str(e)[:60]); time.sleep(2.0*(i+1))
        recs.append(rec); time.sleep(1.15)
    summ[sid] = {'id': sid, 'variants': recs, 'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'source': 'OpenStreetMap Nominatim /search (WGS84)'}
    json.dump(summ, open(SUM, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('== ' + sid)
    for rec in recs:
        print('  Q: ' + rec['query'].encode('unicode_escape').decode())
        for x in rec['results'][:3]:
            print('     %10.5f %10.5f %-26s %s' % (float(x['lon']), float(x['lat']), (str(x.get('category')) + '/' + str(x.get('type')))[:26], (x.get('display_name') or '')[:70].encode('unicode_escape').decode()))
