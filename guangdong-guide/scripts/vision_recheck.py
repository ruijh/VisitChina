import json, subprocess, time
from pathlib import Path
R=Path(r'E:\3D地图\guangdong-guide\research'); C=Path(r'E:\3D地图\guangdong-guide\data\photos\candidates')
items=[('lianzhou_c0',C/'lianzhoudixiahe'/'00.jpg','连州地下河（清远连州，喀斯特溶洞与地下暗河游船）'),('lianzhou_c2',C/'lianzhoudixiahe'/'02.jpg','连州地下河（清远连州，喀斯特溶洞钟乳石与地下暗河）'),('lianzhou_c3',C/'lianzhoudixiahe'/'03.jpg','连州地下河（清远连州，喀斯特溶洞步道、钟乳石与地下河）'),('nanao_c6',C/'nanaodao'/'06.jpg','南澳岛（汕头南澳，青澳湾北回归线标志塔“自然之门”）')]
def run(cmd,t=120):
    r=subprocess.run(cmd,shell=True,capture_output=True,timeout=t); return r.returncode,r.stdout.decode('utf-8','replace'),r.stderr.decode('utf-8','replace')
infos=[]; ups={}
for key,path,desc in items:
    c,o,e=run('mcode-tools upload_temp_url "'+str(path)+'"'); j=json.loads(o); ups[key]=j['temp_url']
    infos.append({'url':j['temp_url'],'prompt':'这是用于广东旅行地图站点实景核验的候选照片，对应「'+desc+'」。请用中文简洁回答：1)画面主体与场景；2)是否与站点一致（是/否/不确定+依据）；3)是否像AI图/地图/截图。'})
    time.sleep(0.3)
ap=R/'vision-args-recheck.json'; ap.write_text(json.dumps({'image_info':infos},ensure_ascii=False),encoding='utf-8')
c,o,e=run('mcode-tools connector call connector__matrix__describe_images --args-file "'+str(ap)+'"',180)
print(o[:9000])
(R/'vision-recheck-raw.json').write_text(json.dumps({'uploads':ups,'raw':o,'error':e},ensure_ascii=False,indent=2),encoding='utf-8')
