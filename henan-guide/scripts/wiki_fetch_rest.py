# -*- coding: utf-8 -*-
"""REST summary fetch (en + zh wikipedia) for coordinates & intro extracts; resumable; writes summary JSON."""
import os, json, time, sys, requests
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'research', 'wiki'); os.makedirs(OUT, exist_ok=True)
S = requests.Session(); S.headers.update({'User-Agent':'henan-guide-research/1.0 (independent facts research)'})
EN = {'longmen-shiku':'Longmen Grottoes','shaolin-si':'Shaolin Monastery','laojunshan':'Laojun Mountain','yuntaishan':'Yuntai Mountain','yinxu':'Yinxu','baimasi':'White Horse Temple','henan-museum':'Henan Museum','qingming-shangheyuan':'Millennium City Park','kaifengfu':'Kaifeng Fu','daxiangguosi':'Daxiangguo Temple','taihang-daxiagu':'Taihang Mountains','hongqi-qu':'Red Flag Canal','longtan-daxiagu':'Longtan Grand Canyon','yaoshan':'Yaoshan','shennongshan':'Shennong Mountain','mangdangshan':'Mangdang Mountain','chayashan':'Chaya Mountain','jigongshan':'Jigong Mountain','wangwushan':'Wangwu Mountain','hangu-guan':'Hangu Pass',
      'guanlin':'Guanlin','zhongyuemiao':'Zhongyue Temple','songyang-shuyuan':'Songyang Academy','songyuesita':'Songyue Pagoda','gaocheng':'Gaocheng Astronomical Observatory','erlitou':'Erlitou culture','yingtianmen':'Yingtian Gate','iron-pagoda':'Iron Pagoda','dragon-pavilion':'Dragon Pavilion','spring-temple-buddha':'Spring Temple Buddha','guoliang':'Guoliang Tunnel','wanxianshan':'Wanxian Mountain','baligou':'Baligou','baiyunshan':'Baiyun Mountain (Henan)','nanwanhu':'Nanwan Lake','jingziguan':'Jingziguan','neixiang':'Neixiang County Government','wuhouci':'Wolong Gang','shanshangan':'Shanshan-Gan Guild Hall','taihaoling':'Taihao Mausoleum','bigansi':'Bigan Temple','erqi':'Erqi Memorial Tower','luoyang-museum':'Luoyang Museum','caocaogaoling':'Cao Cao Mausoleum','songling':'Song Tombs','lijingmen':'Lijing Gate'}
SUMMARY = os.path.join(OUT, '_en-summary.json')
summ = json.load(open(SUMMARY, encoding='utf-8')) if os.path.exists(SUMMARY) else {}
for sid, title in EN.items():
    if sid in summ and summ[sid].get('ok'): continue
    rec = {'id': sid, 'requestedTitle': title, 'ok': False}
    for lang in ('en', 'zh'):
        try:
            r = S.get('https://%s.wikipedia.org/api/rest_v1/page/summary/%s' % (lang, requests.utils.quote(title.replace(' ', '_'), safe='')), timeout=15)
            if r.status_code != 200: rec.setdefault('errors', []).append('%s HTTP %s' % (lang, r.status_code)); continue
            j = r.json()
            if j.get('type') == 'disambiguation': rec.setdefault('errors', []).append('%s disambiguation' % lang); continue
            co = j.get('coordinates') or {}
            rec.update({'ok': True, 'lang': lang, 'resolvedTitle': j.get('title'), 'lon': co.get('lon'), 'lat': co.get('lat'), 'extract': (j.get('extract') or '')[:1200],
                        'pageUrl': (((j.get('content_urls') or {}).get('desktop') or {}).get('page')), 'thumbnail': ((j.get('thumbnail') or {}).get('source')), 'coordSource': '%s.wikipedia REST summary coordinates (WGS84)' % lang,
                        'fetchedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'rawFile': 'en_%s.json' % sid})
            json.dump(j, open(os.path.join(OUT, 'en_%s.json' % sid), 'w', encoding='utf-8'), ensure_ascii=False)
            break
        except Exception as e:
            rec.setdefault('errors', []).append('%s %s' % (lang, type(e).__name__))
    summ[sid] = rec
    json.dump(summ, open(SUMMARY, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(sid, 'OK' if rec['ok'] else 'MISS', rec.get('lon'), rec.get('lat'), (rec.get('resolvedTitle') or '')[:50].encode('unicode_escape').decode()[:60], flush=True)
print('DONE', len([1 for v in summ.values() if v.get('ok')]), '/', len(EN))
