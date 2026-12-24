# -*- coding: utf-8 -*-
"""离线只读：重读实际HTML，解码核对每一站照片和地形资产。"""
import base64, hashlib, io, json, os, re
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROVINCE='zhejiang'
def load(rel):
    with open(os.path.join(ROOT,rel),encoding='utf-8-sig') as f:return json.load(f)
html_path=os.path.join(ROOT,'dist',PROVINCE+'-3d-travel-map.html')
html=open(html_path,encoding='utf-8').read()
built=load('build/data.json')
master=load('data/attractions.json')
selected=load('photos/selected.json')
if isinstance(selected,list):selected={x['id']:x for x in selected}
if isinstance(selected.get('items'),list):selected={x['id']:x for x in selected['items']}
coords=load('research/coords.json')
if isinstance(coords,dict):coords=coords.get('items',coords.get('coords',[]))
coords={x['id']:x for x in coords}
issues=[]
match=re.search(r'<script>\s*window\.__\w+_DATA__ = (.*?);\s*</script>',html,re.S)
if not match:
    raise SystemExit('未找到单文件的数据脚本标记')
data=json.loads(match.group(1))
if len(data.get('attractions',[]))!=20:issues.append('实际HTML并非20站')
if set(data.get('order',[]))!=set(master.get('order',[])):issues.append('最终顺序与主配置不一致')
if set(coords)!=set(master['order']):issues.append('正式核验坐标与站点ID不对应')
external=re.findall(r'<(?:script|img|iframe|audio|video|source)[^>]+src\s*=\s*[\"\']https?://|<link[^>]+href\s*=\s*[\"\']https?://',html,re.I)
if external:issues.append('有外部运行时资源：'+str(external))
if re.search(r'@import\s|\burl\([\"\']?https?://|\bfetch\s*\([\"\']https?://',html,re.I):issues.append('CSS或脚本中包含外部取数')
photos=[]
for a in data.get('attractions',[]):
    a0=next((x for x in built['attractions'] if x['id']==a['id']),None)
    baseline=dict(a0 or {})
    baseline['photo']=dict((a0 or {}).get('photo',{}),src=a.get('photo',{}).get('src',''))
    if baseline!=a:issues.append(a['id']+' HTML内站点和构建数据不同（除预期照片src内联字段外）')
    c=coords.get(a['id'],{})
    if abs(c.get('lng',0)-a['lng'])>.00002 or abs(c.get('lat',0)-a['lat'])>.00002:issues.append(a['id']+' HTML坐标与调查点不一致')
    prefix='data:image/jpeg;base64,'
    src=a.get('photo',{}).get('src','')
    if not src.startswith(prefix):
        issues.append(a['id']+' 不是内联JPEG');continue
    try:
        raw=base64.b64decode(src[len(prefix):],validate=True)
        im=Image.open(io.BytesIO(raw));im.load()
        if im.format!='JPEG':issues.append(a['id']+' 内联图片字节并非JPEG')
        if im.size!=(a['photo']['w'],a['photo']['h']):issues.append(a['id']+' 实际像素/声明像素不一致')
        if min(im.size)<400:issues.append(a['id']+' 像素宽高不足400')
        original=selected.get(a['id'],{})
        if not original.get('checked'):issues.append(a['id']+' 原照片未完成逐站画面/地点/许可核验')
        for key in ('artist','page','license'):
            if not original.get(key) or a['photo'].get(key)!=original.get(key):issues.append(a['id']+' 图源或署名信息与选片记录不一致')
        disk_path=os.path.join(ROOT,'build',a['photo']['file'])
        if not os.path.isfile(disk_path) or open(disk_path,'rb').read()!=raw:issues.append(a['id']+' 嵌入字节与构建照片不同')
        photos.append({'id':a['id'],'name':a['name'],'width':im.width,'height':im.height,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'source':a['photo']['page'],'artist':a['photo']['artist'],'license':a['photo']['license']})
    except Exception as e:issues.append(a['id']+' 内联照片解码异常：'+str(e))
assets={}
for key in ('terrain','normal','mask'):
    src=data.get('assets',{}).get(key,'')
    m=re.fullmatch(r'data:image/(jpeg|png);base64,([A-Za-z0-9+/=]+)',src)
    if not m:
        issues.append(key+' 纹理未完整内联');continue
    raw=base64.b64decode(m.group(2),validate=True)
    im=Image.open(io.BytesIO(raw));im.load()
    expected='terrain.jpg' if key=='terrain' else 'normal.jpg' if key=='normal' else 'mask.png'
    if open(os.path.join(ROOT,'build',expected),'rb').read()!=raw:issues.append(key+' 贴图与build里实际素材不同')
    assets[key]={'format':im.format,'width':im.width,'height':im.height,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
if len({p['sha256'] for p in photos})!=20:issues.append('20张内联图片存在重复，须逐张抽查同名错配')
if len(photos)!=20:issues.append('有效照片不足20张')
report={'province':PROVINCE,'html':html_path,'bytes':len(html.encode('utf-8')),'htmlSha256':hashlib.sha256(html.encode('utf-8')).hexdigest(),'stations':len(photos),'photos':photos,'assets':assets,'externalRuntimeResources':external,'directoryIsolationInputs':[os.path.basename(ROOT),ROOT+'/build','all photos from '+ROOT+'/photos/final'],'pass':not issues,'issues':issues}
with open(os.path.join(ROOT,'research','inline-data-audit.json'),'w',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
print(json.dumps({'province':PROVINCE,'pass':report['pass'],'stations':len(photos),'issues':issues},ensure_ascii=False))
raise SystemExit(bool(issues))
