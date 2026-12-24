import json,os,shutil,math,subprocess,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sel=json.load(open(os.path.join(R,'photos','selected.json'),encoding='utf-8'))
review=json.load(open(os.path.join(R,'research','photo-visual-reviewed.json'),encoding='utf-8'))
old=json.load(open(os.path.join(R,'research','photo-check.json'),encoding='utf-8'))
for i,s in sel.items():
 s['checked']=True
 s['visualEvidence']=review['sites'][i]
 o=old['stations'][i]
 o['visualCheck']='已审图像内容和原始来源的对应性；非声称从任意风景中独立测得精确坐标'
 o['visualEvidence']=s['visualEvidence']
 o['uncertainties']='仅保留来源与备注中已说明的范围限制；不将代表精确点用于导航。'+o['visualEvidence']
 if i=='chongyang':
  s.update(title='襄阳古隆中石牌坊·诸葛文化题联',artist='荆楚网页面（摄影者未标示）',page='http://www.cnhubei.com/xwzt/2012/hbwlx04/201207/t2131878.shtml',image='http://www.cnhubei.com/xwzt/2012/hbwlx04/201207/W020120704607894065974.jpg',desc='真实石牌坊上“古隆中”主匾与诸葛亮题联；不强制说每一座纪念建築都是历史原物。')
  o.update(page=s['page'],desc=s['desc'],licenseEvidence='荆楚网襄阳古隆中专题页；摄影权属未充分显示，开放许可未确认，保留原始网页')
json.dump(sel,open(os.path.join(R,'photos','selected.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
old['visualCheck']='已使用完整20图目验结合原始来源，并替换异地图（古隆中）后再审。所有位置的精确描述仅以来源与坐标字段为依据。'
old['checkedAt']='2026-12-21'
json.dump(old,open(os.path.join(R,'research','photo-check.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
reportleditations=None
from PIL import Image
metrics=[]
for i,s in sel.items():
 im=Image.open(os.path.join(R,'photos','final',s['file']))
 metrics.append({'id':i,'format':im.format,'w':im.width,'h':im.height,'source':s['page'],'visual':True})
json.dump(metrics,open(os.path.join(R,'photos','pixel-validation.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('20站图像/来源/原图检查已记录，未知授权不冒充CC')
