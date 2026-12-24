from pathlib import Path
import json,hashlib,html,re,urllib.request
from PIL import Image
R=Path(__file__).resolve().parents[1];U={'User-Agent':'NeimengguOfflineMap/1.0'}
def clean(x):return html.unescape(re.sub('<[^>]+>','',str(x or '')))
def get(u):
 with urllib.request.urlopen(urllib.request.Request(u,headers=U),timeout=45) as f:return f.read(),f.geturl()
for src,id,key in [('research/raw/final-search-neimenggu_07.json','neimenggu_07','Horse rider'),('research/raw/target-neimenggu_18.json','neimenggu_18','草原风景')]:
 if id=='neimenggu_18' and list((R/'photos/raw_candidates'/id).glob('*.jpg')):continue
 d=json.loads((R/src).read_text(encoding='utf-8'))
 for pg in d['response'].get('query',{}).get('pages',{}).values():
  if key not in pg['title']:continue
  m=pg['imageinfo'][0];e=m['extmetadata'];b,final=get(m.get('thumburl') or m['url']);p=R/'photos/raw_candidates'/id/(hashlib.sha256(pg['title'].encode()).hexdigest()[:10]+'.jpg');p.parent.mkdir(exist_ok=True);p.write_bytes(b)
  with Image.open(p) as im:im.verify()
  with Image.open(p) as im:size=list(im.size)
  rec={'id':id,'file':str(p.relative_to(R)).replace('\\','/'),'title':pg['title'],'page':m['descriptionurl'],'original_url':m['url'],'artist':clean(e.get('Artist',{}).get('value')),'license':clean(e.get('LicenseShortName',{}).get('value')),'licenseUrl':e.get('LicenseUrl',{}).get('value'),'cameraCoordsWgs84':pg.get('coordinates'),'notes':clean(e.get('ImageDescription',{}).get('value')),'decoded_size':size,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'format':'JPEG','checked':False}
  p.with_suffix('.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(rec,ensure_ascii=False))
u='http://grassland.china.com.cn/images/2020-11/10/9fc4d00d-e639-452a-971c-da81ba0ae01d.jpg'
try:
 b,final=get(u);p=R/'photos/raw_candidates/neimenggu_19/luanhe-guan-yongxin.jpg';p.parent.mkdir(exist_ok=True);p.write_bytes(b)
 with Image.open(p) as im:im.verify()
 with Image.open(p) as im:size=list(im.size)
 rec={'id':'neimenggu_19','file':str(p.relative_to(R)).replace('\\','/'),'title':'滦河源国家森林公园的万亩榆木川','page':'https://grassland.china.com.cn/2020-11/10/content_41354959.html','artist':'管永新 / 中国网草原频道特约摄影师','license':'授权未确认（来源页未见开放许可）','licenseUrl':None,'notes':'原页面明确说明森林、榆木川、三道沟林场及摄影师；开放许可未证实。','cameraCoordsWgs84':None,'decoded_size':size,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'format':'JPEG','checked':False,'licenceConfirmed':False,'downloadUrl':final}
 p.with_suffix('.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(rec,ensure_ascii=False))
except Exception as e:print('LUANHE_ERROR',repr(e))
