import json
from pathlib import Path
root=Path(r'E:\3D地图\hebei-guide')
for p in sorted((root/'research'/'entities').glob('*.json')):
 d=json.loads(p.read_text(encoding='utf-8'));print(p.name,[(k,v.get('labels',{}).get('zh',{}).get('value')) for k,v in d.get('entities',{}).items()][:3])
