# -*- coding: utf-8 -*-
import json,subprocess,time
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent
names={'mogao':'莫高窟','mingsha':'鸣沙山月牙泉','yangguan':'阳关烽燧','yumen':'玉门关小方盘城','yadan':'敦煌雅丹','jiayuguan':'嘉峪关关城','zhangye':'张掖七彩丹霞','mati':'马蹄寺石窟','zhangye_dafo':'张掖大佛寺','wuwei_leitai':'武威雷台遗址','tiantishan':'天梯山石窟','yellow_stone':'景泰黄河石林','bingling':'炳灵寺石窟','gansu_museum':'甘肃蘁博物馆','yellow_river':'兰州黄河母亲雕像','maiji':'麦积山石窟','kongtong':'崆峒山','guan_egou':'宕昌官鹅沟','labrang':'夏河拉卜楞寺','zhagana':'扎尕那'}
# Specific title for each child folder; official non-Commons exception is last path.
known={}
limit={'mogao':1,'mingsha':1,'yangguan':1,'yumen':1,'yadan':1,'jiayuguan':1,'zhangye':1,'mati':1,'zhangye_dafo':2,'wuwei_leitai':2,'tiantishan':1,'yellow_stone':1,'bingling':1,'gansu_museum':1,'yellow_river':2,'maiji':1,'kongtong':1,'guan_egou':1,'labrang':1,'zhagana':3}
s=json.loads((ROOT/'candidates.json').read_text(encoding='utf-8'))['items']
cards=[]
for id,name in names.items():
 files=[]
 for c in s[id]:
  if c.get('local_candidate'):
   p=ROOT/c['local_candidate']
   if p.is_file() and p not in files: files.append(p)
 # Prefer the explicitly fetched source, and original Kotoang view instead of crop banner.
 files=[p for p in files if 'banner' not in p.name]
 files=files[-limit[id]:]
 # Misregistration guards: only this station's true filename is eligible.
 if id=='yangguan':files=[p for p in files if p.name=='yangguan.jpg']
 if id=='gansu_museum':files=[p for p in files if p.name=='gansu_museum.jpg']
 if id=='labrang':files=[p for p in files if p.name=='labrang.jpg']
 for p in files:
  with Image.open(p) as im: size=list(im.size)
  if min(size)<400:raise ValueError(f'below requirement: {p} {size}')
  c=next(v for v in s[id] if v.get('local_candidate')==str(p.relative_to(ROOT)).replace('\\','/'))
  cards.append({'id':id,'name':names[id],'path':str(p),'source_title':c['title'],'source_desc':c.get('desc',''),'page':c['page']})
known={}
for ix,c in enumerate(cards):
 op=ROOT/f'view_{ix:02}.json'
 if op.exists():
  old=json.loads(op.read_text(encoding='utf-8'))
  if old.get('results'):continue
 prompt='站点ID='+c['id']+'，名称='+c['name']+'。请仅描述此实景照片的可见主体、建筑/地形/文字；评估与地点相符的证据，并标明哪些只能依靠文件页语境。不可编造不可见细节。就识别此源图，禁止生成或改图。源标题：'+c['source_title']+'。页面描述：'+c['source_desc']
 up=subprocess.run('mcode-tools upload-temp-url "'+c['path']+'"',shell=True,capture_output=True,text=True,encoding='utf-8',errors='replace')
 out={'card':c,'uploadExit':up.returncode,'upload':up.stdout,'uploadErr':up.stderr}
 try:url=json.loads(up.stdout.strip().split('\n{')[-1]+' }')['temp_url']
 except Exception:
  try:url=json.loads(up.stdout[up.stdout.index('{'):])['temp_url']
  except Exception:url=None
 if url:
  (ROOT/'vision-input.json').write_text(json.dumps({'image_info':[{'url':url,'prompt':prompt}]},ensure_ascii=False),encoding='utf-8')
  p=subprocess.run('mcode-tools connector call connector__matrix__describe_images --args-file "'+str(ROOT/'vision-input.json')+'"',shell=True,capture_output=True,text=True,encoding='utf-8',errors='replace')
  out['visionExit']=p.returncode
  out['results']=p.stdout
  out['visionErr']=p.stderr
 op.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
 print('VERIFY',ix,c['id'],out.get('results','upload fail')[-1000:],flush=True)
 time.sleep(1)
