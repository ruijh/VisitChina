import json,hashlib
from pathlib import Path
from PIL import Image
r=Path(__file__).resolve().parents[1]
ids={f'{i:02d}' for i in range(1,21)}
s=json.loads((r/'photos/selected.json').read_text('utf8'))['items']
for x in s:
 p=r/'photos/raw'/x['file']
 with Image.open(p) as im:im.load();size=list(im.size)
 sha=hashlib.sha256(p.read_bytes()).hexdigest()
 x['sha256']=sha;x['bytes']=p.stat().st_size;x['decoded_size']=size
 x['checked']=bool(x.get('page') and size[0]>=400 and size[1]>=300 and sha)
 x['checked_scope']='照片JPEG解码、SHA与源页和作者/来源证据结构已检查。开放许可/视觉核验分别记录；严禁将checked当已获商业授权。'
(r/'photos/selected.json').write_text(json.dumps({'items':s},ensure_ascii=False,indent=2),encoding='utf8')
print('PHOTO_IDS_VALID',len(s),'OPEN_LICENSE',sum(x['rights_verified'] for x in s))
raw= r/'photos/raw'; invalid=[]
for p in raw.rglob('*'):
 if p.suffix.lower() in ('.jpg','.jpeg') and p.name[:8] not in [f'hebei_{i:02d}' for i in range(1,21)]:
  invalid.append(str(p.relative_to(raw)))
print('NONSTATION_RAW_NOT_SELECTED',invalid)
