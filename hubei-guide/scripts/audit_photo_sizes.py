from pathlib import Path
from PIL import Image
import json
root=Path('E:/3D地图/hubei-guide')
sel=json.loads((root/'photos/selected.json').read_text(encoding='UTF-8'))
result=[]
for id, meta in sel.items():
    path=root/'photos/final'/meta['file']
    size=Image.open(path).size if path.exists() else None
    result.append({'id':id,'size':size,'page':meta.get('page'),'artist':meta.get('artist'),'license':meta.get('license')})
(root/'research/photo-size-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('\n'.join(str(x) for x in result if not x['size'] or x['size'][0]<400))
print('总照片数',len(result))
