# -*- coding: utf-8 -*-
import json, subprocess, re, time, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; F=ROOT/'data/photos/final'; R=ROOT/'research'
PROMPTS={
'gztower':('广州塔','广州塔（Canton Tower，广州珠江边扭转网格高塔）'),
'chenjiaci':('陈家祠','陈家祠（广州荔湾清代陈氏书院，岭南祠堂建筑，屋脊彩塑）'),
'danxiashan':('丹霞山','丹霞山（韶关仁化，红色砂砾岩丹霞地貌峰林）'),
'nanhuasi':('南华寺','南华寺（韶关曲江曹溪，禅宗祖庭，寺院山门/殿堂）'),
'kaiping':('开平碉楼与村落','开平碉楼与村落（江门开平自力村，中西合璧多层碉楼与田野）'),
'qixingyan':('七星岩','七星岩（肇庆星湖，喀斯特石灰岩峰林与湖面桥亭）'),
'dinghushan':('鼎湖山','鼎湖山（肇庆，北回归线森林、飞水潭瀑布/湖潭）'),
'huizhouxihu':('惠州西湖','惠州西湖（惠州，城市湖泊、亭桥/游船/塔）'),
'luofushan':('罗浮山','罗浮山（惠州博罗，道教名山，山峰/古观）'),
'guangjiqiao':('广济桥','广济桥（潮州韩江，石墩亭台与浮桥）'),
'nanaodao':('南澳岛','南澳岛（汕头南澳，海岛海岸/渔港/北回归线标志）'),
'zhuhaiyvnv':('珠海渔女','珠海渔女（珠海香炉湾，花岗岩渔女托明珠雕像与海）'),
'dapengsuocheng':('大鹏所城','大鹏所城（深圳大鹏，明代海防所城城门/石板街）'),
'foshanzumiao':('佛山祖庙','佛山祖庙（佛山禅城，岭南庙宇/祖庙古建筑）'),
'lianzhoudixiahe':('连州地下河','连州地下河（清远连州，喀斯特溶洞与地下暗河游船）'),
'meiguangudao':('梅关古道','梅关古道（韶关南雄，梅岭古驿道石关楼）'),
'wanlvhu':('万绿湖','万绿湖（河源东源新丰江水库，广阔绿色湖面与岛屿）'),
'taianlou':('泰安楼','泰安楼（梅州大埔湖寮，方形客家石围楼/围龙屋）'),
'huguangyan':('湖光岩','湖光岩（湛江麻章，玛珥火山湖）'),
'sunyatsen':('孙中山故居','孙中山故居（中山翠亨村，红色两层中西合璧故居楼）')}
def run(cmd, timeout=120):
    r=subprocess.run(cmd, shell=True, capture_output=True, timeout=timeout)
    out=r.stdout.decode('utf-8',errors='replace'); err=r.stderr.decode('utf-8',errors='replace')
    return r.returncode,out,err
uploads={}
for sid in PROMPTS:
    path=str(F/(sid+'.jpg'))
    code,out,err=run('mcode-tools upload_temp_url "'+path+'"',90)
    try:
        j=json.loads(out); uploads[sid]={'temp_url':j.get('temp_url'),'bytes':j.get('bytes'),'mime_type':j.get('mime_type'),'filename':j.get('filename'),'expires_in_seconds':j.get('expires_in_seconds')}
        print('upload',sid,'ok',j.get('bytes'),flush=True)
    except Exception as e:
        uploads[sid]={'error':out[:300]+' | '+err[:200],'returncode':code}; print('upload',sid,'FAIL',uploads[sid],flush=True)
    time.sleep(0.3)
(R/'vision-uploads.json').write_text(json.dumps(uploads,ensure_ascii=False,indent=2),encoding='utf-8')
raw=[]; ids=list(PROMPTS.keys())
for b in range(0,len(ids),4):
    chunk=ids[b:b+4]; infos=[]
    for sid in chunk:
        if not uploads.get(sid,{}).get('temp_url'): continue
        name,desc=PROMPTS[sid]
        prompt=('这是一张要用于中国广东省旅行地图的站点实景照片，对应站点「'+name+'」。'+desc+'。请用中文简洁回答：1) 画面主体与场景是什么；2) 画面是否与该站点一致（是/否/不确定，并说明依据）；3) 有无明显的地点不符、过度人工/生成图、地图或截图等风险。不要臆测，仅根据画面判断。')
        infos.append({'url':uploads[sid]['temp_url'],'prompt':prompt})
    if not infos: continue
    ap=R/('vision-args-%d.json'%(b//4+1)); ap.write_text(json.dumps({'image_info':infos},ensure_ascii=False),encoding='utf-8')
    code,out,err=run('mcode-tools connector call connector__matrix__describe_images --args-file "'+str(ap)+'"',180)
    rec={'batch':b//4+1,'ids':chunk,'returncode':code,'raw':out,'error':err[-500:] if code!=0 else ''}
    try:
        j=json.loads(out); rec['parsed']=j
        for sid,res in zip(chunk,j.get('results',[])): print('VISION',sid,'|',(res.get('description') or res.get('error') or '')[:220].replace('\n',' '),flush=True)
    except Exception as e:
        rec['parseError']=repr(e); print('VISION batch',rec['batch'],'PARSE FAIL',out[:300],err[:200],flush=True)
    raw.append(rec); (R/'vision-raw.json').write_text(json.dumps(raw,ensure_ascii=False,indent=2),encoding='utf-8'); time.sleep(0.6)
print('DONE vision batches',len(raw),flush=True)
