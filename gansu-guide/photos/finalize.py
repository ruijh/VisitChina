# -*- coding: utf-8 -*-
import json,shutil,hashlib
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent
p=json.loads((R/'selected_paths.json').read_text(encoding='utf-8'))
s=json.loads((R/'candidates.json').read_text(encoding='utf-8'))['items']
descs={'mogao':'莫高窟九层楼、洞窟崖壁及栈道，真实外景；不是室内壁画。','mingsha':'沙丘、月牙形泉湖与沿岸阁楼，支持鸣沙山月牙泉。','yangguan':'干旱戈壁中夯土烽燧，对应阳关遗址；不是后建仿古关城。','yumen':'方形夯土城障与戈壁环境，对应玉门关小方盘城。','yadan':'戈壁公路与风蚀雅丹残丘；具体归属由源页佐证。','jiayuguan':'嘉峪关关城夯土城墙、垛口、城楼和瓮城布局。','zhangye':'彩色沉积岩层、丘陵山脊与侵蚀沟谷，支持七彩丹霞。','mati':'红砂岩崖壁上的洞窟、栈道和重檐建筑，马蹄寺石刻实景。','zhangye_dafo':'张掖大佛寺正殿与庭院，不是博物馆藏品或仅文保碑。','wuwei_leitai':'雷台观高台石阶及步云门，是雷台遗址区域；不是墓室或铜奔马展品。','tiantishan':'大佛窟摩崖大佛、胁侍造像及保护檐体，支持天梯山石窟。','yellow_stone':'黄河石林土黄色峰丛与峡谷，高位俯瞰实景。','bingling':'炳灵寺摩崖大佛、梁孔及依崖栈道。','gansu_museum':'甘肃省博物馆新展览大楼实景。','yellow_river':'卧姿母子石雕及黄河母亲花坛题刻。','maiji':'麦积山红色孤峰、密集崖壁栈道与摩崖大佛。','kongtong':'崆峒山上俯瞰崆峒水库，不称为中台或香山建筑照。','guan_egou':'官鹅沟冬季积雪山林、沟谷与水景；地点以省政府英文站正文配图为证。','labrang':'拉卜楞寺河谷全景、僧舍聚落与红色殿堂，不用殿内照片或寺院外街景。','zhagana':'扎尕那村落、坡地与岩壁山景。'}
(R/'final').mkdir(exist_ok=True,parents=True)
items=[]
for id,rel in p.items():
 card=next(c for c in s[id] if c.get('local_candidate')==rel)
 src=R/rel;dst=R/'final'/(id+'.jpg')
 shutil.copyfile(src,dst)
 with Image.open(dst) as im:format=im.format;size=im.size;im.verify()
 with Image.open(dst) as im:im.load()
 assert format=='JPEG' and min(size)>=400,(id,size,format)
 v=json.loads((R/f'vision-{id}.json').read_text(encoding='utf-8'))
 assert v.get('success') and v.get('description') and v['id']==id,(id,'missing vision')
 note=f'实际解码{size[0]}×{size[1]} JPEG；SHA-256={hashlib.sha256(dst.read_bytes()).hexdigest()}。图片理解已看图：{v["description"][:320]} 具体地理身份结合源文件页确认。'
 items.append({'id':id,'file':'photos/final/'+id+'.jpg','page':card['page'],'artist':card.get('artist',''),'license':card.get('license') or '授权情况未确认','title':card['title'],'desc':descs[id],'note':note,'checked':True,'candidates':s[id]})
assert len(items)==20
(R/'selected.json').write_text(json.dumps({'schema_version':1,'checkedDate':'2026-12-22','note':'checked表示已完成实际解码与图片理解看图；雕像、洞窟、遗址、展示馆和杨山等照片不混类。官鹅沟授权未确认。','items':items},ensure_ascii=False,indent=2),encoding='utf-8')
print('validated',len(items))
print(json.dumps([{'id':x['id'],'license':x['license']} for x in items],ensure_ascii=False))
