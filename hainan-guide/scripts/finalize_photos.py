# -*- coding: utf-8 -*-
"""Stage A finalize: copy visually-verified candidates to photos/final, fill data/attractions.json photo fields."""
import os, json, hashlib, shutil, datetime
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, 'photos', 'candidates'); FINAL = os.path.join(ROOT, 'photos', 'final'); os.makedirs(FINAL, exist_ok=True)
WARN = '未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）'
SCOPE = '画面/地点/元数据核验（非商业授权）'
PICKS = {
 'yalongwan': (1, '白色沙滩成排遮阳伞与躺椅，远处月牙形海湾与山体，与亚龙湾海滩度假区相符'),
 'tianyahaijiao': (2, '海边巨石刻红色“南天一柱”，背景海面，与天涯海角景区南天一柱地标相符'),
 'nanshan': (0, '海上白色三面观音圣像立于莲花基座，背景南山山体与海面，与南山文化旅游区海上观音相符'),
 'wuzhizhou': (1, '红色牌楼悬挂“蜈支洲岛”匾额，两尊石狮与游客，与蜈支洲岛景区入口相符'),
 'fenjiezhou': (0, '前景椰林，隔海远望双峰起伏的分界洲岛山体，与分界洲岛隔海方位相符'),
 'daxiaodongtian': (0, '海边巨岩镌刻红色“小洞天”，背景海面，与大小洞天景区小洞天景点相符'),
 'binglanggu': (0, '黎族船形屋风格屋顶建筑群与题刻“槟榔谷”景石，与槟榔谷黎苗文化旅游区入口相符'),
 'yanoda': (2, '雨林中木质栈道配仿藤护栏、两侧热带雨林植被茂密，与呀诺达雨林栈道景观相符'),
 'qiloul': (2, '街道两侧连续骑楼立面与竖式招牌，琼牌车辆与行人，与海口骑楼老街（博爱路片区）街景相符'),
 'leiqiong': (0, '草地灌丛后方两座圆顶火山锥丘体，与雷琼世界地质公园海口园区（火山口）地貌相符'),
 'dongzhaigang': (2, '潮沟水面两侧连片红树林灌木与支柱根，与东寨港红树林湿地景观相符'),
 'dongjiao': (0, '两侧高大椰子树成林夹道，与文昌东郊椰林景观相符'),
 'yudaitan': (1, '沙滩上蓝色景区告示牌，远处河面游船与对岸沙洲，与博鳌玉带滩（万泉河入海口）相符'),
 'wuzhishan': (2, '晴空下尖峰状热带山体（五指山主峰）与山下镇区、椰树，与五指山远景相符'),
 'qixianling': (0, '热带雨林山脊上多座尖峭岩峰并列，与七仙岭峰林景观相符'),
 'dongpo': (0, '白墙灰瓦院落门前立“东坡书院”门牌，游客与古树，与儋州东坡书院入口相符'),
 'shihua': (1, '溶洞内彩灯照射下密集垂挂的钟乳石，与石花水洞洞内景观相符'),
 'tongguling': (0, '航拍海岸岬角山脊，绿植覆盖、礁石岸线与海水，与文昌铜鼓岭相符'),
 'nanwan': (2, '海湾与沙滩上空跨海索道吊厢，对岸为猴岛方向山体，与南湾猴岛跨海索道相符'),
 'xinglong': (0, '椰林、草坪与湖面，远处林带，与兴隆热带植物园园林景观相符'),
}
REJECT = {
 'yalongwan': 'yalongwan_0（入口标牌，非海滩）；yalongwan_2（构图较杂）',
 'tianyahaijiao': 'tianyahaijiao_0（海滩礁石人群无法唯一指向）；tianyahaijiao_1（阴天特征不突出）',
 'nanshan': 'nanshan_1（超宽全景比例过低）；nanshan_2（不二法门牌楼，非核心地标）',
 'wuzhizhou': 'wuzhizhou_0（远景海岛主体偏小）；wuzhizhou_2（普通海滩特征不足）',
 'fenjiezhou': '无其他候选',
 'daxiaodongtian': 'daxiaodongtian_1（“寿”字刻石，非核心景观）',
 'binglanggu': 'binglanggu_1（客栈建筑）；binglanggu_2（步行入口棚亭，缺景区名）',
 'yanoda': 'yanoda_0（山体远景）；yanoda_1（景区入口广场，非雨林核心）',
 'qiloul': 'qiloul_0（博爱北路说明牌，非街景主体）；qiloul_1（街景可用但立面杂乱）；旧候选全为香港骑楼（同名异地，弃用）',
 'leiqiong': '无其他候选',
 'dongzhaigang': 'dongzhaigang_0（红树支柱根特写）；dongzhaigang_1（林下滩涂，特征不突出）',
 'dongjiao': 'dongjiao_1（珊瑚礁海滩，无椰林）；dongjiao_2（椰林海滩与冷亭，题名不清）',
 'yudaitan': 'yudaitan_0（博鳌镇街景）；yudaitan_2（园林塔楼建筑，非玉带滩）',
 'wuzhishan': 'wuzhishan_0（峰体被云雾遮挡）；wuzhishan_1（云海山脊，主峰不明显）',
 'qixianling': 'qixianling_1（海南苏铁植物特写，非七仙岭山景）',
 'dongpo': '旧候选为空；本轮自 Commons Category:Dongpo Academy, Danzhou 补抓',
 'shihua': 'shihua_0（洞内彩灯造型，主体偏塑像）；shihua_2（洞口厅堂，钟乳石不突出）',
 'tongguling': 'tongguling_1（游客中心建筑，非自然景观）',
 'nanwan': 'nanwan_0（码头建筑与缆绳，主体不清）；nanwan_1（索道与渔港，猴岛山体不突出）',
 'xinglong': 'xinglong_1（树干与木栅栏）；xinglong_2（苗圃地与建筑，偏苗圃）',
}
pc = json.load(open(os.path.join(ROOT, 'research', 'photo_candidates.json'), encoding='utf-8'))
att = json.load(open(os.path.join(ROOT, 'data', 'attractions.json'), encoding='utf-8'))
now = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
review = {}; selected = {'version': 1, 'generatedAt': now, 'items': {}}
done = 0
for s in att['stations']:
    sid = s['id']; idx, ev = PICKS[sid]
    cands = pc[sid]['candidates']
    c = next((x for x in cands if (x.get('local') or '').replace('\\', '/').endswith('%s_%d.jpg' % (sid, idx))), None) or cands[idx]
    src = os.path.join(CAND, '%s_%d.jpg' % (sid, idx))
    img = Image.open(src); img.load(); assert img.format == 'JPEG' and img.size[0] >= 400, (sid, img.format, img.size)
    dst = os.path.join(FINAL, sid + '.jpg'); shutil.copyfile(src, dst)
    sha = hashlib.sha256(open(dst, 'rb').read()).hexdigest()
    lic = (c.get('license') or '').strip(); lu = (c.get('licenseUrl') or '').strip(); author = (c.get('artist') or '').strip(); page = (c.get('descriptionurl') or '').strip()
    confirmed = bool(lic and page.startswith('http') and author)
    s['photo'] = {
        'file': 'photos/final/%s.jpg' % sid,
        'title': c.get('title'),
        'author': author, 'sourcePage': page, 'license': lic, 'licenseUrl': lu,
        'description': (c.get('description') or '')[:300],
        'sha256': sha, 'width': img.size[0], 'height': img.size[1], 'naturalWidth': img.size[0],
        'bytes': os.path.getsize(dst),
        'usageConfirmed': confirmed, 'licenseWarning': '' if confirmed else WARN,
        'checked': True, 'checkedScope': SCOPE, 'checkedAt': now, 'visualEvidence': ev,
        'candidate': 'photos/candidates/%s_%d.jpg' % (sid, idx),
    }
    review[sid] = {'pick': '%s_%d' % (sid, idx), 'title': c.get('title'), 'license': lic, 'author': author, 'sourcePage': page,
                   'seen': ev, 'rejected': REJECT[sid], 'rejectedList': [x.strip() for x in REJECT[sid].split('；')], 'checkedAt': now, 'sha256': sha}
    selected['items'][sid] = {'file': 'photos/final/%s.jpg' % sid, 'candidate': 'photos/candidates/%s_%d.jpg' % (sid, idx), 'sha256': sha, 'width': img.size[0], 'height': img.size[1], 'title': c.get('title'), 'author': author, 'license': lic, 'licenseUrl': lu, 'sourcePage': page, 'checked': True, 'visualEvidence': ev}
    done += 1
att['photoUpdatedAt'] = now
json.dump(att, open(os.path.join(ROOT, 'data', 'attractions.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(review, open(os.path.join(ROOT, 'research', 'photo_review.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(selected, open(os.path.join(ROOT, 'photos', 'selected.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('finalized', done, 'confirmed', sum(1 for s in att['stations'] if s['photo']['usageConfirmed']), 'checked', sum(1 for s in att['stations'] if s['photo']['checked']))
print('top licensePolicy:', str(att.get('licensePolicy'))[:160])
for s in att['stations']:
    p = s['photo']; print(s['id'], p['width'], 'x', p['height'], p['license'], '|', p['author'][:28], '|', p['sha256'][:10])
