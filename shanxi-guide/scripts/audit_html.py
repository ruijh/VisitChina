# -*- coding: utf-8 -*-
from pathlib import Path
from PIL import Image
from io import BytesIO
import base64,hashlib,json,re
root=Path(__file__).resolve().parents[1]
path=root/'dist/shanxi-3d-travel-map.html'
html=path.read_text('utf-8')
match=re.search(r'window\.__SHANXI_DATA__ = (.*?);\s*</script>',html,re.S)
assert match,'HTML data missing'
data=json.loads(match[1])
assert len(data['attractions'])==20 and len(data['order'])==20
required=['ticket','booking','hours','transport','bestSeason','duration']
rows=[]
for a in data['attractions']:
    assert a['lat']==next(c for c in json.loads((root/'research/coords.json').read_text('utf-8'))['items'] if c['id']==a['id'])['lat']
    assert len(a['highlights'])>=4 and len(set(a['highlights']))==len(a['highlights'])
    assert len(a['tips'])>=3 and a['summary'] and a['sources']
    assert all(u.startswith('https://') for u in a['sources'])
    assert all(a['practical'].get(k) for k in required)
    assert a['photo']['page'].startswith('https://') and a['photo']['artist'] and a['photo']['license']
    src=a['photo']['src'];assert src.startswith('data:image/jpeg;base64,')
    raw=base64.b64decode(src.split(',',1)[1]);im=Image.open(BytesIO(raw));assert im.format=='JPEG';im.load()
    expected=root/'build/photos'/(a['id']+'.jpg')
    assert raw==expected.read_bytes(),a['id']+' real JPEG differs from build source'
    assert raw[:2]==b'\xff\xd8' and raw[-2:]==b'\xff\xd9'
    rows.append({'id':a['id'],'highlights':len(a['highlights']),'tips':len(a['tips']),'practicalFields':len(required),'inlineJPEG_SHA256':hashlib.sha256(raw).hexdigest(),'license':a['photo']['license']})
for k,fn in [('terrain','terrain.jpg'),('normal','normal.jpg'),('mask','mask.png')]:
    raw=base64.b64decode(data['assets'][k].split(',',1)[1]);im=Image.open(BytesIO(raw));im.load();assert raw==(root/'build'/fn).read_bytes()
orig=json.loads((root/'photos/selected.json').read_text('utf-8'))['items']
assert len({p['sha256'] for p in orig})==20
for a in data['attractions']:
    p=next(x for x in orig if x['id']==a['id'])
    with Image.open(root/'photos/final'/p['file']) as im:assert im.format=='JPEG';im.load()
    assert hashlib.sha256((root/'photos/final'/p['file']).read_bytes()).hexdigest()==p['sha256']
assert len(re.findall(r'<script\b[^>]+\bsrc=',html,re.I))==0
assert len(re.findall(r'<link\b[^>]+\brel=[\"\']stylesheet',html,re.I))==0
assert not re.search(r'(?:src|href)=["\']https?://',html,re.I),'HTML tag引用外部URL'
assert '未证实开放许可' in data['attractions'][15]['photo']['license'] and '未证实' in data['attractions'][15]['photo']['note']
report={'pass':True,'file':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size,'external_script_or_stylesheet_count':0,'inline_photo_count':len(rows),'inline_images_are_exact_build_files':True,'original_photo_hashes_verified':20,'terrain_normal_mask_exact':True,'minimum_highlights':min(x['highlights'] for x in rows),'minimum_tips':min(x['tips'] for x in rows),'practical_fields':required,'stations':rows,'license_risk':{'shanxi_16':'未证实开放许可；真实来源、作者及风险仍明示。'}}
(root/'research/html-inline-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps({x:y for x,y in report.items() if x not in ['stations','license_risk']},ensure_ascii=False,indent=2))
