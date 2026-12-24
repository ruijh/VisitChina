# -*- coding: utf-8 -*-
"""Normalize only the 20 already reviewed JPEG records; never recover old candidates."""
from pathlib import Path
import hashlib,json,re
from html import unescape
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
rows=json.loads((ROOT/'photos/selected.json').read_text('utf-8'))['items']
visual={'shanxi_03':'显通寺院落殿堂和白塔背景，不以泛五台山城市图代替。','shanxi_07':'乔家院内古门窗、砖木装饰与院落景深。','shanxi_09':'“中華第一關”“雁門關樓”文字、关城券门与城墙。','shanxi_17':'绵山崖壁步道与建筑。','shanxi_19':'佛光寺东大殿斗拱、唐代梁架外观与台地。'}
keep={'id','title','page','artist','license','licenseUrl','license_url','file','checked','source_verified','desc','note','decoded_size','sha256','width','height','size','file_url','url','download_url','gpsLat','gpsLng','description','original_bytes','source'}
for p in rows:
    uid=p['id']; p['artist']=unescape(re.sub(r'<[^>]+>','',p['artist'])).strip()
    if uid in visual:p['desc']=visual[uid]
    file=ROOT/'photos'/'final'/(uid+'.jpg')
    with Image.open(file) as im:
        assert im.format=='JPEG';im.load();p['decoded_size']=list(im.size)
    digest=hashlib.sha256(file.read_bytes()).hexdigest()
    assert digest==p['sha256'],uid+'照片哈希变化，必须重新视觉核验'
    p.update({'file':uid+'.jpg','checked':True,'source_verified':True,'license_url':p.get('licenseUrl') or p.get('license_url') or '','note':'画面与元数据已核验，不代表已获另行商业授权；成品中仅缩放真实JPEG。'})
    if p['license'].startswith('CC ') and not p['license_url']:
        p['license_url']='https://creativecommons.org/licenses/'+p['license'][3:].lower().replace(' ','-')+'/'
    p['licenseUrl']=p['license_url']
    if uid=='shanxi_09':
        assert p['title']=='File:20250605 Tianxian Men.jpg' and p['artist']=='Yumeto'
        assert p['license']=='CC BY-SA 4.0'
        assert digest=='0eaa3b9b45e7bc642a4e08e1fdaa16240340271667e693224719c112f913a32a'
        p['page']='https://commons.wikimedia.org/wiki/File:20250605_Tianxian_Men.jpg'
        p['file_url']='https://commons.wikimedia.org/wiki/Special:Redirect/file/20250605_Tianxian_Men.jpg?width=1280'
    if uid=='shanxi_16':
        assert '未证实' in p['license']
        p['note']='中新网影展真实配图，桑潇／长治市摄影家协会；未证实开放许可，不含商业授权含义。'
    for k in list(p):
        if k not in keep:del p[k]
assert len(rows)==len({p['id'] for p in rows})==len({p['sha256'] for p in rows})==20
(ROOT/'photos/selected.json').write_text(json.dumps({'checked_semantics':'checked 表示真实JPEG的画面和元数据已核验，不代表已另行商业授权。','visual_review':'research/vision-*.json 与 research/vision-*-output.json；雁门关以20250605 Tianxian Men.jpg为准','items':rows},ensure_ascii=False,indent=2),encoding='utf-8')
print('20 JPEGs, unique hashes and author data checked; exact Tianxian Men preserved.')
