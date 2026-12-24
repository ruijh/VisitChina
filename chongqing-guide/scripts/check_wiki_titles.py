import json,time,urllib.parse,urllib.request
from pathlib import Path
R=Path(r'E:/3D地图/chongqing-guide')
UA={'User-Agent':'ChongqingTravelMap/1.0 (research; offline travel map)'}
cand={'hongyadong':['洪崖洞民俗风貌区'],'jiefangbei':['抗战胜利纪功碑暨人民解放纪念碑'],'ciqikou':['磁器口古镇'],'liziba':['李子坝站'],'changjiangsuodao':['重庆长江索道','长江索道'],'nanshanyikeshu':['南山 (重庆)','一棵树观景台'],'chaotianmen':['朝天门','重庆来福士广场'],'sanxiamuseum':['重庆中国三峡博物馆'],'renmindalitang':['重庆市人民大礼堂'],'huguangguiguan':['重庆湖广会馆'],'baigongguan':['白公馆'],'zhazidong':['渣滓洞'],'dazushike':['大足石刻','宝顶山摩崖造像'],'wulongtianshengsanqiao':['天生三桥','武隆喀斯特'],'xiannvshan':['仙女山','仙女山国家森林公园'],'jinfoshan':['金佛山'],'wushanxiaosanxia':['巫山小三峡','小三峡'],'baidicheng':['白帝城','瞿塘峡'],'fengduguicheng':['丰都名山','丰都鬼城'],'youyangtaohuayuan':['酉阳土家族苗族自治县']}
out={}
for sid,ts in cand.items():
  u='https://zh.wikipedia.org/w/api.php?action=query&redirects=1&format=json&titles='+urllib.parse.quote('|'.join(ts))
  for att in range(3):
    try:
      req=urllib.request.Request(u,headers=UA)
      with urllib.request.urlopen(req,timeout=30) as r: j=json.loads(r.read().decode('utf-8'))
      pages=list(j['query']['pages'].values()); out[sid]=[{'title':p['title'],'exists':'missing' not in p,'pageid':p.get('pageid')} for p in pages]
      tg=[n for n in j['query'].get('redirects',{}).values()] if isinstance(j['query'].get('redirects'),dict) else []
      print(sid,[(p['title'],'missing' not in p) for p in pages]); break
    except Exception as e:
      time.sleep(2+att*2); out[sid]=[{'error':repr(e)[:60]}]; print('ERR',sid,repr(e)[:60])
  time.sleep(1.0)
(R/'research/wiki-title-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf-8')