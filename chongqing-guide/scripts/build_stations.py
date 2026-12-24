import json,re,glob
from pathlib import Path
from shapely.geometry import shape,Point,Polygon
from shapely.strtree import STRtree
R=Path(__file__).resolve().parents[1]
CAUTION='未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）'
DYN='参考，以官方当日公告为准'
DIS='票价、开放时间、预约方式等动态信息均为参考，以官方当日公告为准。'
raw=[]
for p in sorted((R/'data/stations-src').glob('part*.json')):
  arr=json.loads(p.read_text('utf-8')); raw+=arr; print(p.name,len(arr))
prov=shape(json.loads((R/'data/boundary/chongqing_province_wgs84.geojson').read_text('utf-8'))['features'][0]['geometry'])
w=json.loads((R/'data/geo/osm_map_water.json').read_text('utf-8'))['features']
polys=[Polygon(pl[0],pl[1:]) for f in w for pl in f['polygons']]; tree=STRtree(polys)
wc=json.loads((R/'research/wiki-title-check.json').read_text('utf-8'))
wc2=json.loads((R/'research/wiki-title-check2.json').read_text('utf-8'))
wiki_ok={}
for src in (wc,wc2):
  for k,v in src.items():
    if isinstance(v,list):
      for x in v:
        if x.get('exists'): wiki_ok[x['title']]=x.get('pageid')
stations=[]; ev=[]; errs=[]
for i,s in enumerate(raw):
  sid=s['id']; s['order']=i+1; s['coordSystem']='WGS84'
  osmurl=f"https://www.openstreetmap.org/{s['osmType']}/{s['osmId']}"
  s['osmUrl']=osmurl
  s['coordSource']={'primary':'OpenStreetMap / Nominatim（OSM 实体检索）','osmFeature':f"{s['osmType']}/{s['osmId']}",'osmUrl':osmurl,'wikiCrossCheck':[t for t in (s.get('wikiTitle'),s.get('wikiTitle2')) if t],'retrieved':'2026-12-24','precisionNote':s['coordNote'],'precisePoint':bool(s['precisePoint'])}
  s['dynamicDisclaimer']=DIS; s['licenseCaution']=CAUTION
  s['photo']={'file':None,'url':None,'author':None,'license':None,'licenseUrl':None,'sourcePage':None,'sha256':None,'naturalWidth':None,'naturalHeight':None,'bytes':None,'usageConfirmed':False,'licenseWarning':CAUTION,'checked':False,'checkedScope':None,'caption':None}
  s['sourcesDetailed']=[{'url':u,'kind':'wikipedia' if 'wikipedia.org' in u else 'osm' if 'openstreetmap.org' in u else 'official'} for u in s['sources']]
  p=Point(s['lon'],s['lat'])
  inprov=prov.contains(p); inw=any(polys[j].contains(p) for j in tree.query(p))
  chk={'id':sid,'inProvince':bool(inprov),'inWaterPolygon':bool(inw),'precisePoint':s['precisePoint'],'wikiVerified':[t for t in (s.get('wikiTitle'),s.get('wikiTitle2')) if t and t in wiki_ok],'wikiUnverified':[t for t in (s.get('wikiTitle'),s.get('wikiTitle2')) if t and t not in wiki_ok]}
  ev.append(chk); stations.append(s)
  if not inprov: errs.append(sid+' outside province')
  if len(s['highlights'])<5: errs.append(sid+' highlights')
  if len(s['tips'])<3: errs.append(sid+' tips')
  pr=s['practical']
  for k in ('ticket','booking','hours','transport','bestSeason','duration'):
    if not pr.get(k): errs.append(sid+' practical '+k)
  for k in ('ticket','booking','hours'):
    if DYN not in pr.get(k,''): errs.append(sid+' dynamic phrase '+k)
  if len(s['sources'])<2 or not all(re.match(r'^https?://',u) for u in s['sources']): errs.append(sid+' sources')
  if not s.get('kind') or not s.get('kindLabel') or not s.get('coordNote'): errs.append(sid+' kind/coordNote')
  if not isinstance(s['precisePoint'],bool): errs.append(sid+' precisePoint')
ids=[s['id'] for s in stations]
if len(stations)!=20: errs.append('count '+str(len(stations)))
if len(set(ids))!=len(ids): errs.append('dup ids')
doc={'meta':{'province':'重庆市','provinceAdcode':'500000','count':len(stations),'coordSystem':'WGS84','generated':'2026-12-24','dynamicDisclaimer':DIS,'licenseCaution':CAUTION,'objectKindVocabulary':sorted({s['kind'] for s in stations}),'preciseRule':'precisePoint=true 表示代表点对应可定位的具体建筑/景点；false 表示大范围景区，坐标为景区代表点，非精确入口，不作米级导航承诺'},'stations':stations}
(R/'data/stations.json').write_text(json.dumps(doc,ensure_ascii=False,indent=1),'utf-8')
evd={'stage':2,'count':len(stations),'ids':ids,'checks':ev,'kinds':{k:[s['id'] for s in stations if s['kind']==k] for k in sorted({s['kind'] for s in stations})},'largeScenicNonPrecise':[s['id'] for s in stations if not s['precisePoint']]}
(R/'research/stations-evidence.json').write_text(json.dumps(evd,ensure_ascii=False,indent=1),'utf-8')
print('STATIONS',len(stations),'ERRORS',len(errs),errs[:12])
print('inWater flags',[c['id'] for c in ev if c['inWaterPolygon']])
print('wikiUnverified',[(c['id'],c['wikiUnverified']) for c in ev if c['wikiUnverified']])
print('kinds',evd['kinds']); print('largeScenic',evd['largeScenicNonPrecise'])