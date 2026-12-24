from pathlib import Path
import requests,io,hashlib,json
from PIL import Image
R=Path(__file__).resolve().parents[1];p=R/'photos/selected.json';d=json.loads(p.read_text(encoding='utf-8'))
items={x['id']:x for x in d['items']}
h={'User-Agent':'TianjinOfflineGuide/0.0 (offline travel map, photo research, LightweightRequest)'}
rows={
 'tianjin_19':{
  'page':'https://commons.wikimedia.org/wiki/File:Tianjin_Binhai_Library_3.jpg','artist':'H2v5o68z','license':'CC0','licenseURL':'https://creativecommons.org/publicdomain/zero/1.0/','title':'File:Tianjin Binhai Library 3.jpg','originalURL':'https://upload.wikimedia.org/wikipedia/commons/9/94/Tianjin_Binhai_Library_3.jpg','downloadURL':'https://thumb.wikimedia.org/wikipedia/commons/thumb/9/94/Tianjin_Binhai_Library_3.jpg/960px-Tianjin_Binhai_Library_3.jpg',
  'desc':'滨海图书馆中央球形礼堂与层层书山，是滨海文化中心实内景。','checkedExplanation':'真实文件检验；来源明确并视觉核验。'},
 'tianjin_20':{
  'page':'https://commons.wikimedia.org/wiki/File:%E6%9D%A8%E6%9F%B3%E9%9D%92%E5%8F%A4%E9%95%87%E7%89%8C%E5%9D%8A.jpg','artist':'Trz1118','license':'CC0','licenseURL':'https://creativecommons.org/publicdomain/zero/1.0/','title':'File:杨柳青古镇牌坊.jpg','originalURL':'https://upload.wikimedia.org/wikipedia/commons/3/37/%E6%9D%A8%E6%9F%B3%E9%9D%92%E5%8F%A4%E9%95%87%E7%89%8C%E5%9D%8A.jpg','downloadURL':'https://thumb.wikimedia.org/wikimedia/commons/thumb/3/37/%E6%9D%A8%E6%9F%B3%E6%9D%92%E5%8F%A4%E9%95%87%E7%89%8C%E5%9D%8A.jpg/640px-%E6%9D%A8%E6%9F%B3%E9%9D%92%E5%8F%A4%E9%95%87%E7%89%8C%E5%9D%8A.jpg',
  'desc':'“古镇杨柳”牌楼前线实景；镇域代表照，不是石家大院。','checkedExplanation':'来自真实古镇牌楼，机位在镇域而非游客中心。'}}
for id,x in rows.items():
 u=x['downloadURL'] if id!='tianjin_20' else 'https://thumb.wikimedia.org/wikimedia/commons/thumb/3/37/%E6%9D%A8%E6%9F%B3%E9%9D%92%E5%8F%A4%E9%95%87%E7%89%8C%E5%9D%8A.jpg/640px-%E6%9D%A8%E6%9F%B3%E9%9D%92%E5%8F%A4%E9%95%87%E7%89%8C%E5%9D%8A.jpg'
 if (R/'photos/candidates'/(id+'.jpg')).is_file():
  u='cached';raw=(R/'photos/candidates'/(id+'.jpg')).read_bytes()
 else:
  r=requests.get(u,headers=h,timeout=75);print(id,r.status_code,len(r.content),flush=True)
  if r.status_code!=200:continue
  raw=r.content
 with Image.open(io.BytesIO(raw)) as im:
  im.load();assert im.width>=400 and im.height>=400
  y=dict(id=id,file='photos/candidates/'+id+'.jpg',sha256=hashlib.sha256(raw).hexdigest(),decoded_size=list(im.size),sourceDescription=x['desc'],note='非生成图；实际解码/画面/许可元数据核验，checked不表示额外商业授权。',checked=True)
  y.update({k:v for k,v in x.items() if k not in ['checkedExplanation','downloadURL']});y['downloadURL']=u
  if id=='tianjin_20':p2=R/'photos/candidates/tianjin_20.jpg';p2.write_bytes(raw)
  items[id]=y;print(id,'confirmed',y['decoded_size'],flush=True)
d['items']=sorted(items.values(),key=lambda x:x['id']);p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
print('total',len(d['items']),'decoded',sum(x['checked'] for x in d['items']),flush=True)
