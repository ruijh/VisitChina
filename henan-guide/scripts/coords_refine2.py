# -*- coding: utf-8 -*-
import os, json, time, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'nominatim')
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (one-off geographic research)'})
Q = {'yuntaishan': ['\u4e91\u53f0\u5c71', '\u6731\u8438\u5cf0', '\u7ea2\u77f3\u5ce1 \u4fee\u6b66', '\u5cb8\u4e0a\u4e61'], 'longtan-daxiagu': ['\u9f99\u6f6d\u5ce1', '\u9f99\u6f6d\u5927\u5ce1\u8c37\u98ce\u666f\u533a', '\u77f3\u4e95\u9547 \u65b0\u5b89\u53bf'], 'shennongshan': ['\u795e\u519c\u5c71', '\u7d2b\u91d1\u9876', '\u795e\u519c\u5c71 \u6c81\u9633\u5e02'],
 'mangdangshan': ['\u8292\u7800\u5c71', '\u6c49\u6881\u738b\u5893\u7fa4', '\u8292\u5c71\u9547 \u6c38\u57ce'], 'wuhouci': ['\u5357\u9633\u6b66\u4faf\u7960', '\u5367\u9f99\u5c97', '\u6b66\u4faf\u7960 \u5357\u9633\u5e02'], 'nanwanhu': ['\u5357\u6e7e\u6e56', '\u5357\u6e7e\u6e56 \u4fe1\u9633'], 'baligou': ['\u516b\u91cc\u6c9f', '\u516b\u91cc\u6c9f \u8f89\u53bf'], 'baiyunshan': ['\u767d\u4e91\u5c71 \u5d69\u53bf', '\u767d\u4e91\u5c71\u98ce\u666f\u533a'], 'wanxianshan': ['\u4e07\u4ed9\u5c71', '\u90ed\u4eae\u6d1e', '\u5357\u576a \u8f89\u53bf'], 'wangwushan': ['\u738b\u5c4b\u5c71', '\u738b\u5c4b\u5c71 \u666f\u533a']}
for sid, qs in Q.items():
    print('== ' + sid)
    for q in qs:
        try:
            r = S.get('https://nominatim.openstreetmap.org/search', params={'q': q, 'format':'jsonv2', 'limit':'5', 'countrycodes':'cn', 'accept-language':'zh-CN', 'viewbox':'110.0,36.8,117.0,31.0', 'bounded':'1', 'addressdetails':'1'}, timeout=30)
            arr = r.json() if r.status_code == 200 else []
        except Exception as e:
            arr = []; print('   ERR', type(e).__name__)
        print('  Q: ' + q.encode('unicode_escape').decode())
        for x in arr[:4]:
            print('     %10.5f %10.5f %-26s %s' % (float(x['lon']), float(x['lat']), (str(x.get('category')) + '/' + str(x.get('type')))[:26], (x.get('display_name') or '')[:64].encode('unicode_escape').decode()))
        time.sleep(1.15)
