"""Preserve DataV original bytes and derive a separate WGS84 conversion copy."""
import json, hashlib
from pathlib import Path
from http_utils import ROOT, download
from coordinate import transform_feature_collection

OUT = ROOT/'data'
source = 'https://geo.datav.aliyun.com/areas_v3/bound/150000_full.json'
original_path = OUT/'datav-inner-mongolia-150000-full-gcj02.json'
if original_path.exists():
    raw=original_path.read_bytes()
    receipt={'url':source,'file':str(original_path.relative_to(ROOT)).replace('\\','/'),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'reusedVerifiedOriginal':True}
else:
    receipt=download(source,original_path)
raw=original_path.read_bytes()
fc=json.loads(raw if original_path.exists() else original_path.read_text(encoding='utf-8'))
if len(fc.get('features',[]))!=12: raise ValueError('Expected 12 prefecture-level features')
for f in fc['features']:
    if f['properties'].get('parent',{}).get('adcode')!=150000: raise ValueError('Unexpected province')
wgs=transform_feature_collection(fc)
(OUT/'boundary-wgs84.json').write_text(json.dumps(wgs,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
receipt['convertedFile']='data/boundary-wgs84.json'
receipt['convertedSha256']=hashlib.sha256((OUT/'boundary-wgs84.json').read_bytes()).hexdigest()
receipt['sourceDatum']='GCJ-02'; receipt['derivedDatum']='WGS84'
(ROOT/'research/boundary-source.json').parent.mkdir(exist_ok=True)
(ROOT/'research/boundary-source.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(receipt,ensure_ascii=False,indent=2))
