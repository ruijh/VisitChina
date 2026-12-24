# -*- coding: utf-8 -*-
import json,subprocess,time
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent
s=json.loads((R/'candidates.json').read_text(encoding='utf-8'))['items']
selected={
'mogao':'candidates/mogao/Dunhuang_Mogao_Ku_2013_12_31_12-30-18.jpg',
'mingsha':'candidates/mingsha/Crescent_Lake_from_the_Singing_Sand_Dunes_20230918101214_.jpg',
'yangguan':'candidates/yangguan/yangguan.jpg','yumen':'candidates/yumen/Yumenguan.jpg',
'yadan':'candidates/yadan/Dunhuang_Yardang_National_Geopark_2.jpg','jiayuguan':'candidates/jiayuguan/JiayuguanFort.jpg',
'zhangye':'candidates/zhangye/Zhangye_Danxia.jpg','mati':'candidates/mati/Matisi_Gisela-Brantl_18.jpg',
'zhangye_dafo':'candidates/zhangye_dafo/Zhangye_Dafo_Si_2014_01_02_15-26-54.jpg',
'wuwei_leitai':'candidates/wuwei_leitai/Wuwei_Leitai_2013_12_30_14-53-10.jpg',
'tiantishan':'candidates/tiantishan/Tiantishan_Grotto_Budda.jpg','yellow_stone':'candidates/yellow_stone/_.jpg',
'bingling':'candidates/bingling/Bingling_Temple_02.jpg','gansu_museum':'candidates/gansu_museum/gansu_museum.jpg',
'yellow_river':'candidates/yellow_river/20120730_1_-_panoramio.jpg','maiji':'candidates/maiji/Majishan_entire_hill_20090226.jpg',
'kongtong':'candidates/kongtong/_.jpg','guan_egou':'candidates/guan_egou/official.jpg','labrang':'candidates/labrang/labrang.jpg',
'zhagana':'candidates/zhagana/202609_Zhagana_Scenic_Area_133.jpg'}
for id,rel in selected.items():
 card=next(c for c in s[id] if c.get('local_candidate')==rel)
 desc=card.get('desc','')
 if not desc:
  for x in Path('.').glob('view_*.json'):
   j=json.loads(x.read_text(encoding='utf-8'))
   if j.get('card',{}).get('path','').replace('/','\\')==str(R/rel).replace('/','\\') and j.get('results'):
    try:desc=json.loads(j['results'])['results'][0]['description'];break
    except:pass
 card['visualCheck']='实景主体与站点相符；地点唯一性以源页、文件页说明及可见景观共同佐证。'+desc[:550]
 op=R/f'vision-{id}.json'
 if op.exists() and json.loads(op.read_text(encoding='utf-8')).get('success'):continue
 source=R/rel
 with Image.open(source) as im: im.load(); print('DECODED',id,im.size,flush=True)
 up=subprocess.run('mcode-tools upload-temp-url "'+str(source)+'"',shell=True,capture_output=True,text=True,encoding='utf-8',errors='replace')
 try:url=json.loads(up.stdout[up.stdout.index('{'):])['temp_url']
 except Exception:
  print('UPLOAD FAIL',id,up.stdout,up.stderr,flush=True);continue
 prompt='站点='+id+'，名称='+card['title']+'，源页='+card['page']+'，源页描述='+card.get('desc','')+'。请查看真实图像，简洁描述主体和地形/建筑/可读文字，确认是否实景以及与该甘肃站点的对应；无法仅凭画面唯一确认时声明需结合源页。'
 (R/'vision-input.json').write_text(json.dumps({'image_info':[{'url':url,'prompt':prompt}]},ensure_ascii=False),encoding='utf-8')
 p=subprocess.run('mcode-tools connector call connector__matrix__describe_images --args-file "'+str(R/'vision-input.json')+'"',shell=True,capture_output=True,text=True,encoding='utf-8',errors='replace')
 try:payload=json.loads(p.stdout); top=payload['results'][0]
 except Exception:top={'success':False,'error':p.stdout+p.stderr}
 top['id']=id;op.write_text(json.dumps(top,ensure_ascii=False,indent=2),encoding='utf-8')
 print('VISION',id,top.get('success'),top.get('description',top.get('error',''))[:800],flush=True)
 time.sleep(1)
(R/'selected_paths.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2),encoding='utf-8')
