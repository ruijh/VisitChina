import sys,json,time,requests
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
R=Path(__file__).resolve().parents[1]
UA={'User-Agent':'ChongqingTravelMap/1.0 (offline research photo check; contact: local-research@example.org)'}
C='https://commons.wikimedia.org/w/api.php'
PREFIX={
'jiefangbei':['Jiefangbei','解放碑','Liberation Monument Chongqing'],'liziba':['Liziba','李子坝'],
'changjiangsuodao':['Yangtze River Cableway','Changjiang Cableway','长江索道'],
'nanshanyikeshu':['Yikeshu','Nanshan Chongqing','一棵树'],'chaotianmen':['Chaotianmen','朝天门','Raffles City Chongqing'],
'zhazidong':['Zhazidong','渣滓洞'],'dazushike':['Dazu','大足石刻'],'jinfoshan':['Jinfo','金佛山'],
'wushanxiaosanxia':['Xiaosanxia','Wushan','小三峡','巫山'],'youyangtaohuayuan':['Taohuayuan','Youyang','桃花源','酉阳'],
'ciqikou':['Ciqikou','磁器口'],'huguangguiguan':['Huguang','湖广会馆'],'wulongtianshengsanqiao':['Wulong','Tiankeng','天生三桥'],
'xiannvshan':['Xiannv','仙女山'],'baidicheng':['Baidicheng','White Emperor City'],'fengduguicheng':['Fengdu','丰都']}
ZH={'jiefangbei':'抗战胜利纪功碑暨人民解放纪念碑','liziba':'李子坝站','changjiangsuodao':'長江索道','nanshanyikeshu':'南山 (重庆)','chaotianmen':'朝天门','sanxiamuseum':'重庆中国三峡博物馆','renmindalitang':'重庆市人民大礼堂','huguangguiguan':'重庆湖广会馆','baigongguan':'白公馆','zhazidong':'渣滓洞','dazushike':'大足石刻','wulongtianshengsanqiao':'天生三桥','xiannvshan':'仙女山','jinfoshan':'金佛山','wushanxiaosanxia':'巫山小三峡','baidicheng':'白帝城','fengduguicheng':'丰都名山','youyangtaohuayuan':'酉阳桃花源','hongyadong':'洪崖洞民俗风貌区','ciqikou':'磁器口古镇'}
EN={'jiefangbei':'Jiefangbei','liziba':'Liziba station','changjiangsuodao':'Yangtze River Cableway','nanshanyikeshu':'Nanshan, Chongqing','chaotianmen':'Chaotianmen','sanxiamuseum':'Three Gorges Museum','renmindalitang':'Great Hall of the People, Chongqing','huguangguiguan':'Huguang Guild Hall','baigongguan':'Baigongguan','zhazidong':'Zhazidong','dazushike':'Dazu Rock Carvings','wulongtianshengsanqiao':'Three Natural Bridges','xiannvshan':'Fairy Mountain','jinfoshan':'Jinfo Mountain','wushanxiaosanxia':'Lesser Three Gorges','baidicheng':'Baidicheng','fengduguicheng':'Fengdu Ghost City','youyangtaohuayuan':'Taohuayuan','hongyadong':'Hongya Cave','ciqikou':'Ciqikou'}
def get(url,p,tries=6):
  for a in range(tries):
    try:
      r=requests.get(url,params=p,headers=UA,timeout=30)
      if r.status_code==429: time.sleep(8+a*6); continue
      j=r.json()
      if 'error' in j:
        if 'busy' in json.dumps(j): time.sleep(6+a*4); continue
        return j
      return j
    except Exception: time.sleep(4+a*3)
  return None
out={'categories':{},'pageimages':{}}
for sid,prefs in PREFIX.items():
  cats=[]
  for pre in prefs:
    j=get(C,{'action':'query','format':'json','formatversion':2,'list':'allcategories','acprefix':pre,'aclimit':8,'acprop':'size'})
    for x in (j or {}).get('query',{}).get('allcategories',[]):
      if x.get('files',0)>0 or x.get('subcats',0)>0: cats.append(x['category'])
    time.sleep(0.6)
  cats=list(dict.fromkeys(cats)); out['categories'][sid]=cats
  print('CAT',sid,len(cats),cats[:8])
for lang,mp in [('zh',ZH),('en',EN)]:
  titles='|'.join(mp.values()); host=lang+'.wikipedia.org'
  j=get('https://'+host+'/w/api.php',{'action':'query','format':'json','formatversion':2,'prop':'pageimages','piprop':'thumbnail|name|original','pithumbsize':1600,'redirects':1,'titles':titles},tries=8)
  if not j: print('PAGEIMG_FAIL',lang); continue
  q=j.get('query',{}); norm={x['from']:x['to'] for x in q.get('normalized',[])}
  for p in q.get('pages',[]):
    if 'missing' in p: continue
    sid=next((k for k,v in mp.items() if norm.get(v,v)==p['title'] or v==p['title']),None)
    if sid: out['pageimages'].setdefault(sid,{})[lang]={'title':p['title'],'pageimage':p.get('pageimage'),'thumbnail':(p.get('thumbnail') or {}).get('source'),'original':(p.get('original') or {}).get('source')}
  print('PAGEIMG',lang,sum(1 for k in out['pageimages'] if lang in out['pageimages'][k]))
  time.sleep(1.2)
(R/'research'/'photo-source-probe.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf-8')
print('PI',{k:(v.get('zh',{}).get('pageimage'),v.get('en',{}).get('pageimage')) for k,v in out['pageimages'].items()})
