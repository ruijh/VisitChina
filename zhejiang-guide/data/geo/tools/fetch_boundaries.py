# -*- coding: utf-8 -*-
import hashlib,json,os,time,urllib.request
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'data'/'geo';OUT.mkdir(parents=True,exist_ok=True)
UA='ZhejiangGuideGeoInput/1.0 (independent offline educational 3D map)'
rows=[]
for name,adcode,expected in [('zhejiang_full.json',330000,11),('zhejiang_outline.json',330000,1)]:
 url=f'https://geo.datav.aliyun.com/areas_v3/bound/{adcode}'+('_full.json' if expected==11 else'.json');out=OUT/name
 try:
  data=json.loads(out.read_text(encoding='utf-8'));features=data.get('features',[])
  if len(features)!=expected:raise ValueError('缓存边界数量错误')
 except Exception:
  for attempt in range(5):
   try:
    req=urllib.request.Request(url,headers={'User-Agent':UA})
    with urllib.request.urlopen(req,timeout=60)as r:raw=r.read()
    data=json.loads(raw.decode('utf-8'));features=data.get('features',[])
    if len(features)!=expected:raise ValueError('DataV边界数量错误')
    if any(f.get('properties',{}).get('parent',{}).get('adcode')!=330000 for f in features) and expected==11:raise ValueError('市界 parent 不是浙江')
    tmp=OUT/(name+'.part');tmp.write_bytes(raw);os.replace(tmp,out);break
   except Exception as exc:
    if attempt==4:raise
    print('Retry',name,str(exc),flush=True);time.sleep(2+attempt*2)
 def coords(g):
  for poly in (g['coordinates'] if g['type']=='MultiPolygon' else[g['coordinates']]):
   for ring in poly:
    for p in ring:yield p
 values=[p for f in features for p in coords(f['geometry'])]
 rows.append({'file':'data/geo/'+name,'url':url,'bbox':{'lng0':min(p[0]for p in values),'lat0':min(p[1]for p in values),'lng1':max(p[0]for p in values),'lat1':max(p[1]for p in values)},'bytes':out.stat().st_size,'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'names':[f['properties'].get('name')for f in features],'adcode':[f['properties'].get('adcode')for f in features]})
print(json.dumps({'downloadedAt':datetime.now(timezone.utc).isoformat(),'source':'高德 DataV.GeoAtlas areas_v3','coordinateSystem':'GCJ-02（原样保存；build负责转换WGS84）','boundaries':rows},ensure_ascii=False,indent=2))
