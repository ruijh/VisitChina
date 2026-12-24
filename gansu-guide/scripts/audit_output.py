# -*- coding: utf-8 -*-
import hashlib,json,re,base64,io
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
PROVINCE=ROOT.name.removesuffix('-guide')
assert PROVINCE in ('sichuan','gansu')
def load(rel):
 with (ROOT/rel).open(encoding='utf-8-sig') as f:return json.load(f)
def rows(value):
 if isinstance(value,list):return value
 return value.get('items') or value.get('coords') or []
master=load('data/attractions.json');coords={x['id']:x for x in rows(load('research/coords.json'))};photos={x['id']:x for x in rows(load('photos/selected.json'))}
filename=ROOT/'dist'/(PROVINCE+'-3d-travel-map.html');html=filename.read_text(encoding='utf-8')
marker=re.search(r'<script>\s*window\.__[A-Z]+_DATA__ = (.*?);\s*</script>',html,re.S)
issues=[];points=[];images=[]
if not marker:issues.append('HTML缺少内联数据');packed=None
else:packed=json.loads(marker.group(1))
data=load('build/data.json')
if not re.search(r'window.__'+PROVINCE.upper()+r'_DATA__',html):issues.append('省别数据变量错误')
external=re.findall(r"<(?:script|img|iframe)[^>]+src=[\"\']https?://|<link[^>]+href=[\"\']https?://", html, re.I)
if external:issues.append('HTML存在运行时网络依赖')
for a in data['attractions']:
 sid=a['id'];c=coords.get(sid,{});ph=photos.get(sid,{})
 if not c or abs(c['lng']-a['lng'])>0.00002 or abs(c['lat']-a['lat'])>0.00002:issues.append(sid+'与代表点证据不一致')
 if not a['coordSource'].startswith('http') or not a['coordNotes']:issues.append(sid+'缺少坐标来源或精度说明')
 if not ph.get('checked') or (a['photo']['artist'],a['photo']['page'],a['photo']['license'])!=(ph['artist'],ph['page'],ph['license']):issues.append(sid+'照片来源/许可与选定资料不一致')
 if not packed:continue
 target=next((p for p in packed['attractions'] if p['id']==sid),None);src=(target or {}).get('photo',{}).get('src','')
 entry={'id':sid,'source':a['photo']['page'],'author':a['photo']['artist'],'license':a['photo']['license']}
 if src.startswith('data:image/jpeg;base64,'):
  raw=base64.b64decode(src.split(',',1)[1]);entry['bytes']=len(raw);entry['sha256']=hashlib.sha256(raw).hexdigest()
  with Image.open(io.BytesIO(raw)) as im:im.load();entry['size']=list(im.size);entry['format']=im.format
  if min(entry['size'])<399:issues.append(sid+'嵌入图像尺寸不达标')
 else:issues.append(sid+'照片未内联')
 images.append(entry)
 points.append({'id':sid,'name':a['name'],'city':a['city'],'representativeLng':a['lng'],'representativeLat':a['lat'],'coordSource':a['coordSource'],'accuracyNotes':a['coordNotes']})
if len(points)!=20 or len(master['order'])!=20 or data['order']!=master['order']:issues.append('站点数量或导览顺序错误')
if packed and (packed['order']!=master['order'] or packed['bbox']!=data['bbox'] or not all(packed['assets'][x].startswith('data:image/') for x in ('terrain','normal','mask'))):issues.append('地形/数据/贴图未按本省配置内联')
for asset in ('terrain','normal','mask'):
 if packed:
  raw=base64.b64decode(packed['assets'][asset].split(',',1)[1])
  with Image.open(io.BytesIO(raw)) as im:im.load()
if 'sichuan-guide' in str(ROOT) and 'gansu-guide' in str(ROOT):issues.append('工作目录异常')
report={'province':PROVINCE,'projectRoot':str(ROOT),'file':str(filename),'bytes':filename.stat().st_size,'sha256':hashlib.sha256(filename.read_bytes()).hexdigest(),'stationCount':len(points),'htmlRuntimeNetworkDependencies':external,'allPhotosEmbedded':len(images)==20 and all('bytes' in i for i in images),'prefectureCount':len(data['prefectures']),'riverCount':len(data['rivers']),'topCityLabels':[c for c in data['cities'] if c['level']==1],'representativePoints':points,'embeddedPhotoEvidence':images,'passBeforeBrowser':not issues,'issues':issues}
(ROOT/'research'/'output-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(PROVINCE,'HTML实体数据/来源/路径/内联审计',not issues,issues)
raise SystemExit(bool(issues))
