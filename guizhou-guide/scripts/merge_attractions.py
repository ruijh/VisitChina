"""Merge and validate 20 Guizhou station research batches into data/attractions.json."""
import os,json,glob,re,time,collections
from shapely.geometry import Point, shape
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R=os.path.join(ROOT,'research'); D=os.path.join(ROOT,'data')
WARN='未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）'
PKEYS=['ticket','booking','hours','transport','bestSeason','duration']
prov=shape(json.load(open(os.path.join(D,'guizhou_outline_wgs84.json'),encoding='utf-8'))['features'][0]['geometry'])
stations=[]
for fp in sorted(glob.glob(os.path.join(R,'stations_*.json'))):
    arr=json.load(open(fp,encoding='utf-8')); stations+=arr
stations.sort(key=lambda x:x['order'])
errs=[]; per=[]; ids=set()
for i,s in enumerate(stations):
    e=[]
    sid=s.get('id',''); 
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',sid): e.append('bad id')
    if sid in ids: e.append('duplicate id')
    ids.add(sid)
    if s.get('order')!=i+1: e.append('order mismatch')
    for k in ('name','city','county','summary','objectKind','objectKindLabel','coordinateRole','coordinateAccuracy'):
        if not isinstance(s.get(k),str) or len(s.get(k,'').strip())<2: e.append('missing '+k)
    if not isinstance(s.get('nonExactEntrance'),bool): e.append('nonExactEntrance not bool')
    if s.get('objectKind')=='large_scenic_area' and s.get('nonExactEntrance') is not True: e.append('large scenic area must be nonExactEntrance')
    c=s.get('coordinates',{}); lat=c.get('lat'); lon=c.get('lon')
    if not (isinstance(lat,(int,float)) and isinstance(lon,(int,float))): e.append('bad coords')
    else:
        if not prov.contains(Point(lon,lat)): e.append('point outside Guizhou')
        if not (103.5<lon<109.7 and 24.5<lat<29.3): e.append('coords outside bbox')
    cs=s.get('coordinateSource',{})
    if not (isinstance(cs.get('url'),str) and cs['url'].startswith('http')): e.append('bad coordinateSource.url')
    if not cs.get('name'): e.append('missing coordinateSource.name')
    hl=s.get('highlights',[])
    if len(hl)<5: e.append('highlights<5')
    if len({h.get('title') for h in hl})!=len(hl): e.append('duplicate highlight titles')
    for h in hl:
        if not h.get('title') or not h.get('detail') or len(h['detail'])<8: e.append('weak highlight')
    tp=s.get('tips',[])
    if len(tp)<3: e.append('tips<3')
    for h in tp:
        if not h.get('title') or not h.get('detail') or len(h['detail'])<8: e.append('weak tip')
    pr=s.get('practical',{})
    for k in PKEYS:
        if not isinstance(pr.get(k),str) or len(pr[k].strip())<5: e.append('practical missing '+k)
    for k in ('ticket','booking','hours'):
        v=pr.get(k,'')
        if '参考' not in v or '以官方当日公告为准' not in v: e.append('dynamic wording missing in '+k)
    src=s.get('sources',[])
    if len(src)<2: e.append('sources<2')
    for x in src:
        if not (isinstance(x.get('url'),str) and x['url'].startswith('http')): e.append('bad source url')
        if not x.get('title') or not x.get('publisher'): e.append('source metadata missing')
    if len({x.get('url') for x in src})!=len(src): e.append('duplicate source url')
    ph=s.get('photo',{})
    if ph.get('usageConfirmed') is not False: e.append('photo.usageConfirmed not false')
    if ph.get('checked') is not False: e.append('photo.checked not false')
    if ph.get('checkedScope') is not None: e.append('photo.checkedScope not null')
    if ph.get('licenseWarning')!=WARN: e.append('photo licenseWarning mismatch')
    per.append({'id':sid,'order':s.get('order'),'name':s.get('name'),'city':s.get('city'),'ok':not e,'errors':e,'highlights':len(hl),'tips':len(tp),'sources':len(src),'objectKind':s.get('objectKind'),'nonExactEntrance':s.get('nonExactEntrance')})
    for x in e: errs.append(sid+': '+x)
# uniqueness of names, 20 count, prefecture coverage (strip 自治州 etc)
names={s['name'] for s in stations}
if len(stations)!=20: errs.append('count != 20: %d'%len(stations))
if len(names)!=len(stations): errs.append('duplicate names')
city_norm=lambda c: c.replace('布依族苗族自治州','').replace('苗族侗族自治州','').replace('彝族回族苗族自治州','').replace('市','')
cities=collections.Counter(city_norm(s['city']) for s in stations)
# map expected
expected={'贵阳','遵义','六盘水','安顺','毕节','铜仁','黔东南','黔南','黔西南'}
if set(cities)!=expected: errs.append('prefecture coverage mismatch: '+str(sorted(cities)))
meta={'province':'贵州省','provinceId':'guizhou','title':'贵州省 20 站中文交互式 3D 旅行地图 — 景点资料','schemaVersion':1,'stationCount':len(stations),'generatedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'crs':'WGS-84 (EPSG:4326)',
 'coordinatePolicy':'坐标为真实地点或景区代表点的 WGS-84 经纬度；大范围景区与部分村寨/古镇为范围或核心区代表点，不宣称精确入口或米级导航；具体入口、停车场、检票口以官方导航和现场标识为准。',
 'dynamicInfoNotice':'门票、开放时间、预约规则与交通均为动态信息；资料中的价格与时段仅为参考，出行前必须以景区官方当日公告和官方购票平台为准。',
 'photoLicenseWarning':WARN,'photoPolicy':'photo.checked/checkedScope 仅用于将来的画面、地点与元数据核验；未确认开放许可前 usageConfirmed 必须保持 false，页面与报告必须显示许可警示；checked:true 不代表分发授权。',
 'photoStatus':'阶段 2 仅预留 photo 字段；尚未下载照片。所有站点 usageConfirmed=false, checked=false, checkedScope=null。',
 'priceReference':{'name':'贵州省政府定价景区门票及景区内交通运输服务价格清单（2025年版）','publisher':'毕节市人民政府门户网站（转载省价格清单）','url':'https://www.bijie.gov.cn/bm/bjsfzggw/zwgk/jghsf/zfdj/202502/P020250217539272668912.xlsx','localFile':'research/gov_price_list_2025_rows.json','note':'仅覆盖政府定价景区且为2025年版；市场调节价、特许经营项目、淡旺季与优惠以官方当日公告为准。'},
 'coverageByPrefecture':dict(cities),'objectKindCounts':dict(collections.Counter(s['objectKind'] for s in stations)),
 'sourceCounts':{'totalSourceEntries':sum(len(s['sources']) for s in stations),'uniqueUrls':len({x['url'] for s in stations for x in s['sources']})},
 'researchEvidence':['research/stations_01_04.json','research/stations_05_08.json','research/stations_09_12.json','research/stations_13_16.json','research/stations_17_20.json','research/coords_wikipedia_candidates.json','research/coords_nominatim.json','research/coords_nominatim_extra.json','research/coords_wikidata.json','research/web_evidence_batch2.json','research/web_evidence_batch3.json','research/web_evidence_batch4.json','research/web_evidence_batch5.json','research/web_evidence_batch6.json','research/official_excerpts_batch1.json','research/gov_price_list_2025.xlsx','research/gov_price_list_2025_rows.json']}
audit={'generatedAt':meta['generatedAt'],'count':len(stations),'ids':[s['id'] for s in stations],'names':[s['name'] for s in stations],'perStation':per,'coverageByPrefecture':dict(cities),'objectKindCounts':meta['objectKindCounts'],'errors':errs,'pass':not errs}
if not errs:
    json.dump({'meta':meta,'attractions':stations},open(os.path.join(D,'attractions.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
json.dump(audit,open(os.path.join(R,'attractions_audit.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(json.dumps({'pass':audit['pass'],'count':len(stations),'errors':errs,'coverage':dict(cities),'objectKinds':meta['objectKindCounts'],'sources':meta['sourceCounts'],'minHighlights':min(p['highlights'] for p in per),'minTips':min(p['tips'] for p in per),'nonExactEntranceCount':sum(1 for s in stations if s['nonExactEntrance'])},ensure_ascii=False,indent=1))
if errs: raise SystemExit(1)
