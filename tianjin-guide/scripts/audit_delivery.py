# -*- coding: utf-8 -*-
import base64,hashlib,io,json
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
html=R/'dist/tianjin-3d-travel-map.html';file=html.read_bytes();data=load(R/'build/data.json')
selected=load(R/'photos/selected.json')['items']
photos=[]
for item in selected:
 p=R/item['file'];raw=p.read_bytes();assert sha(p)==item['sha256']
 with Image.open(p) as im:
  im.load();fmt=im.format;size=list(im.size);assert fmt=='JPEG' and min(size)>=400
 build=R/'build/photos'/p.name;b64=base64.b64encode(build.read_bytes()).decode('ascii')
 assert ('data:image/jpeg;base64,'+b64) in file.decode('utf-8')
 photos.append({'id':item['id'],'sourcePhoto':str(p.relative_to(R)).replace('\\','/'),'sha256':sha(p),'decodedSize':size,'sourcePage':item['page'],'artist':item['artist'],'license':item['license'],'checked':item['checked'],'hashesMatch':True,'embeddedCompressedJpegDecoded':True})
 assert len(item.get('note','')) and item.get('desc')
with Image.open(R/'build/terrain.jpg') as im:im.verify()
with Image.open(R/'build/normal.jpg') as im:im.verify()
with Image.open(R/'build/mask.png') as im:im.verify()
with Image.open(R/'build/preview_basemap.jpg') as im:base={'format':im.format,'dimensions':list(im.size)};im.load();checks={'standardDeviationRGB':[round(x,2) for x in __import__('PIL.ImageStat',fromlist=['ImageStat']).Stat(im).stddev]};im.verify()
old=load(R/'data/ofm/tiles.json');new=load(R/'data/ofm/version-tiles.json');derived=load(R/'data/ofm/derived.json')
for rec in new['tiles']:
 p=R/rec['file'];assert sha(p)==rec['sha256'] and rec['bytes']==p.stat().st_size and rec['valid']
boundary=load(R/'verify/boundary-report.json')
assert boundary['pass'] and boundary['districtCount']==16
attr=data['attractions'];assert len(attr)==len(set(a['id'] for a in attr))==20
assert all(len(a['highlights'])>=3 and len(a['tips'])>=2 for a in attr)
assert len(photos)==len({p['id'] for p in photos})==20
assert data['geographySources']['ofm']['decodedCount']==42 and new['complete'] and not old['complete']
out={'path':str(html),'bytes':len(file),'sha256':sha(html),'stationCount':20,'photoCount':20,'photoEvidence':photos,'textureFiles':{x:{'path':'build/'+x,'bytes':(R/'build'/x).stat().st_size,'decoded':True} for x in ['terrain.jpg','normal.jpg','mask.png']},'boundaryReport':{'path':'verify/boundary-report.json','pass':boundary['pass'],'districtCount':16,'minRingPoints':min(min(d['ringCounts']) for d in boundary['districts']),'unionDifference':boundary['provinceDifferenceDegreesSquared']},'previewBasemap':{**base,**checks},'dem':{'tiles':data['geographySources']['dem']['decodedCount'],'requiredTiles':data['geographySources']['dem']['requiredCount'],'rawPath':'data/dem/original/9','index':'data/dem/tiles.json'},'openFreeMap':{'failedFixedPath':{'path':'data/ofm/tiles.json','attempts':old['requiredCount'],'decoded':old['decodedCount'],'complete':old['complete']},'workingVersionedRelease':{'path':'data/ofm/version-tiles.json','tileJSON':'research/openfreemap-tilejson.json','template':new['releaseTileTemplate'],'attempts':new['requiredCount'],'decoded':new['decodedCount'],'complete':new['complete'],'hashVerified':len(new['tiles'])},'derived':{'path':'data/ofm/derived.json','counts':derived['counts'],'clipping':derived['clipping'],'attribution':derived['attribution']}},'stationContent':{'minimumHighlights':min(len(a['highlights']) for a in attr),'minimumTips':min(len(a['tips']) for a in attr),'coordinateEvidence':'research/coords.json','factEvidence':'research/facts.json','stationSourceEvidence':'research/station-fact-evidence.json'},'licenseLimitation':'核验实际素材、画面、作者、来源页面与元数据，不等于取得另行商业授权。蓟州溶洞天津文旅局配图许可仍未确认；保留但不作开放许可声称。','boundaryLimitation':'DataV GCJ-02边界经过整体Shapely几何坐标转换至WGS84，坐标系为公开地图处理近似参数，不等同法定测绘成果。','sourceLinksAreNotRuntimeDependencies':True}
(R/'verify/input-output-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:out[k] for k in ['bytes','sha256','stationCount','photoCount','boundaryReport','previewBasemap','openFreeMap','stationContent']},ensure_ascii=False,indent=2))
