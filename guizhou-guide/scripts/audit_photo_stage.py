import json, hashlib
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[1]
d=json.loads((root/'data/attractions.json').read_text(encoding='utf-8'))
required={'file','url','author','license','licenseUrl','sourcePage','sha256','naturalWidth','naturalHeight','bytes','usageConfirmed','licenseWarning','checked','checkedScope','caption'}
assert len(d['attractions'])==20 and len({x['id'] for x in d['attractions']})==20
checked=[]
for a in d['attractions']:
 p=a['photo']
 if not p.get('checked'):
  assert not p.get('usageConfirmed') and 'file' not in p
  assert p['licenseWarning']=='未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）'
  checked.append(a['id']);continue
 assert required <= p.keys(),(a['id'],required-p.keys())
 assert p['usageConfirmed'] and p['checkedScope'] and p['sourcePage'].startswith('https://commons.wikimedia.org/')
 f=root/p['file'];data=f.read_bytes()
 with Image.open(f) as image:
  image.verify()
 with Image.open(f) as image:
  assert image.format=='JPEG' and image.size==(p['naturalWidth'],p['naturalHeight'])
  assert image.width>=400
 assert len(data)==p['bytes'] and hashlib.sha256(data).hexdigest()==p['sha256']
 assert p['caption'] and isinstance(p['caption'],str) and p['license'] and p['author']
 print('MATCH',a['id'],image.size,p['license'])
print('PASS',len(d['attractions'])-len(checked),'decodable JPEGs; unconfirmed=',checked)
finals=list((root/'photos/final').glob('*.jpg'))
print('final JPEG count',len(finals))
assert len(finals)==17
print('PASS: all 20 ids retained, all fields, JPEG decode, >=400 width, byte sizes and SHA256 match')
