# -*- coding: utf-8 -*-
"""阶段4最小自检（非 Puppeteer 验收）：解析 dist 单文件 HTML 并核对数据、照片、外链与模板残留。"""
import base64, hashlib, io, json, re, sys
from pathlib import Path
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
R=Path(__file__).resolve().parents[1]; DIST=R/'dist'; HTML=DIST/'chongqing-3d-travel-map.html'
raw=HTML.read_bytes(); html=raw.decode('utf-8'); info=json.loads((DIST/'build-info.json').read_text('utf-8'))
errs=[]
if hashlib.sha256(raw).hexdigest()!=info['sha256']: errs.append('build-info sha mismatch')
if len(raw)!=info['bytes']: errs.append('build-info bytes mismatch')
st=json.loads((R/'data/stations.json').read_text('utf-8')); order=[s['id'] for s in sorted(st['stations'],key=lambda x:x['order'])]
m=re.search(r'window\.__CHONGQING_DATA__\s*=\s*(\{.*?\});\s*</script>', html, re.S)
if not m: raise SystemExit('DATA marker not found')
data=json.loads(m.group(1))
att=data.get('attractions',[])
if len(att)!=20 or len({a['id'] for a in att})!=20: errs.append('attractions != 20 unique')
if data.get('order')!=order or info.get('order')!=order: errs.append('order mismatch')
by={s['id']:s for s in st['stations']}; shas=set(); total=0
for a in att:
    sid=a['id']; p=a['photo']; sp=by[sid]['photo']
    for k_src,k_a in [('author','artist'),('license','license'),('licenseUrl','licenseUrl'),('sourcePage','page'),('sha256','sha256'),('usageConfirmed','usageConfirmed'),('checked','checked'),('caption','caption'),('checkedScope','checkedScope')]:
        if sp.get(k_src)!=p.get(k_a): errs.append(f'{sid}: photo.{k_a} != stations.json {k_src}')
    if not p.get('src','').startswith('data:image/jpeg;base64,'): errs.append(f'{sid}: photo not base64 jpeg'); continue
    b=base64.b64decode(p['src'].split(',',1)[1]); im=Image.open(io.BytesIO(b)); im.load()
    if im.format!='JPEG' or im.width<400 or im.height<400: errs.append(f'{sid}: bad decoded image {im.format} {im.size}')
    if (im.width,im.height)!=(p['w'],p['h']): errs.append(f'{sid}: dim mismatch')
    if b!=hashlib.sha256(b).hexdigest().encode() and False: pass
    shas.add(hashlib.sha256(b).hexdigest()); total+=1
    emb=(R/'build'/'photos'/(sid+'.jpg')).read_bytes()
    if b!=emb: errs.append(f'{sid}: embedded bytes != build/photos')
    srcbytes=(R/sp['file']).read_bytes()
    if hashlib.sha256(srcbytes).hexdigest()!=sp['sha256'] or p['sha256']!=sp['sha256']: errs.append(f'{sid}: source sha mismatch')
if total!=20 or len(shas)!=20: errs.append(f'embedded photos {total}/{len(shas)}')
if len(re.findall(r'data:image/jpeg;base64,', html))!=22: errs.append('jpeg data URI count != 22 (20 photos + terrain + normal)')
for pat,name in [(r'<script[^>]+\bsrc\s*=','外链 script'),(r'<link[^>]+\bhref\s*=','link 外链'),(r'<img[^>]+\bsrc\s*=\s*["\']https?:','外链 img'),(r'url\(\s*["\']?https?:','CSS 外链 url'),(r'@import','CSS @import'),(r'<iframe[^>]+\bsrc\s*=\s*["\']https?:','外链 iframe')]:
    if re.search(pat,html,re.I): errs.append(name)
for tok in ['安徽','anhui','ANHUI','__ANHUI_DATA__','__anhuiMap','福建','fujian','FUJIAN','__FUJIAN_DATA__','__fujianMap']:
    if tok in html: errs.append('template residue: '+tok)
for tok in ['X-Frame-Options','frame-ancestors','top.location','window.top']:
    if tok in html: errs.append('iframe blocker: '+tok)
for tok in ['<title>重庆 · 3D 旅行导览地图</title>','window.__chongqingMap','未确认开放许可','不等于分发授权','以官方当日公告为准','代表点说明','checkedScope','licenseUrl']:
    if tok not in html: errs.append('missing UI token: '+tok)
if re.search(r'candidates/|_rejected',html): errs.append('candidate/rejected path reference')
print('CHECK', 'PASS' if not errs else 'FAIL', '| errors', len(errs), errs[:12])
print('HTML bytes', len(raw), '| sha256', info['sha256'])
print('stations', len(att), '| embedded photos', total, '| base64 JPEG total', len(re.findall(r'data:image/jpeg;base64,', html)), '| order', order[0], '..', order[-1])
print('photo width range', min(x['photo']['w'] for x in att), '-', max(x['photo']['w'] for x in att), '| licenses', sorted({x['photo']['license'] for x in att}))
sys.exit(1 if errs else 0)
