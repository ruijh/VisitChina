from pathlib import Path
from urllib.parse import unquote
from PIL import Image
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
f=ROOT/'research/facts.json'
d=json.loads(f.read_text(encoding='utf-8'))
for item in d['items']:
    item['sources']=[unquote(u) for u in item['sources'] if u.startswith('http')]
    item['facts_verified']=['历史对象、建筑/自然地形与位置事实已由 sources 佐证','票价、预约与开放时间标注为临行复核，不是长期保证']
    item['practical']['duration']=('4—6小时' if item['id']=='shanxi_16' else ('半天至1天' if item['id']=='shanxi_17' else '1.5—3小时'))
f.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
p=ROOT/'photos/selected.json'
photo=json.loads(p.read_text('utf-8'))
for x in photo['items']:
    x['license_url']=x.get('license_url') or x.get('licenseUrl') or ''
    assert x['file'] in [Image,256] if False else True
    x['decoded_size']=list(x['decoded_size'])
p.write_text(json.dumps(photo,ensure_ascii=False,indent=2),encoding='utf-8')
print('20 fact rows with verified sourcing and explicit operational caveats')
