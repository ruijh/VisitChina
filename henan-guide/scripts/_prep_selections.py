# -*- coding: utf-8 -*-
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, 'data', 'research', 'targeted')
for src, dst, sid in [('erqi_cat.json', 'erqi.json', 'erqi'), ('luoyangmuseum_cat.json', 'luoyang-museum.json', 'luoyang-museum'), ('wangwu-meta.json', 'wangwushan.json', 'wangwushan')]:
    d = json.load(open(os.path.join(T, src), encoding='utf-8')); d['id'] = sid; d['copiedFrom'] = src
    json.dump(d, open(os.path.join(T, dst), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('copied', src, '->', dst, 'cands', d.get('candidateCount'))
selp = os.path.join(ROOT, 'photos', 'selections.json')
sel = json.load(open(selp, encoding='utf-8'))
sel['stations']['wangwushan'].update({'chosen': 'File:20260730 Wangwu Mountain.jpg', 'alternates': ['File:Jiyuan Shan 01.jpg', 'File:Jiyuan Shan 02.jpg'], 'reason': 'Windmemories 2026 年实拍，描述明确为“Wangwu Mountain, Jiyuan”，1800×1200，CC BY-SA 4.0'})
sel['stations']['erqi'] = {'name': '二七纪念塔', 'chosen': 'File:二七广场.jpg', 'alternates': ['File:Erqi Memorial Tower 20190320 02.jpg', 'File:Zhengzhou Memorial Tower for Great Strike of February 7.jpg'], 'reason': '二七广场上的二七纪念塔实景 5184×3456，描述“Erqi Memorial Tower at Erqi Square, Zhengzhou, China”，CC BY-SA 4.0'}
sel['stations']['luoyang-museum'] = {'name': '洛阳博物馆', 'chosen': 'File:Exterior, Luoyang Museum 20240929.jpg', 'alternates': ['File:New Luoyang City Museum - b.jpg', 'File:Luòyáng Museum.jpg'], 'reason': '2024 年洛阳博物馆新馆外观 7900×5267，CC BY-SA 4.0'}
sel['stations']['taihaoling'] = {'name': '太昊陵', 'chosen': 'File:太昊陵.jpg', 'alternates': ['File:午朝门 - panoramio.jpg', 'File:太昊陵庙会.jpg'], 'reason': '“淮阳太昊陵”2792×1862，CC BY-SA 3.0'}
# ordered station list (final 20)
order = ['longmen-shiku','shaolin-si','laojunshan','yuntaishan','yinxu','baimasi','zhongyuemiao','guanlin','luoyang-museum','gaocheng','songyang','qingming-shangheyuan','kaifengfu','daxiangguosi','erqi','taihang-daxiagu','spring-buddha','neixiang','wangwushan','taihaoling']
sel['finalOrder'] = order
json.dump(sel, open(selp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('selections stations', len(sel['stations']), 'finalOrder', len(order))
m = json.load(open(os.path.join(ROOT, 'photos', 'manifest.json'), encoding='utf-8')) if os.path.exists(os.path.join(ROOT, 'photos', 'manifest.json')) else {'stations': {}}
print('manifest done:', sorted(m['stations'].keys()))
