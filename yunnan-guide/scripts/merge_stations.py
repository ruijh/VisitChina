# -*- coding: utf-8 -*-
"""Merge research/stations_batch*.json + coordinates.json -> data/attractions.json."""
import os, json, time, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES=os.path.join(ROOT,'research'); DATA=os.path.join(ROOT,'data')
WARN='未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）'
coords=json.load(open(os.path.join(RES,'coordinates.json'),encoding='utf-8'))
cmap={s['id']:s for s in coords['stations']}
stations=[]
for i in range(1,6):
    fp=os.path.join(RES,'stations_batch%d.json'%i)
    arr=json.load(open(fp,encoding='utf-8'))
    for s in arr:
        if s['id'] in cmap:
            c=cmap[s['id']]
            s['lat']=c['lat']; s['lon']=c['lon']
            s['coordSource']='OpenStreetMap via Nominatim (WGS-84 / EPSG:4326, ODbL)'
            s['coordSourceUrl']=c['sourceUrl']; s['coordSourcePage']=c['sourcePage']
            s['coordSourceDisplayName']=c['displayName']; s['osmType']=c['osmType']; s['osmId']=c['osmId']
            s['representativePointType']=c['representativePointType']; s['precisionNote']=c['precisionNote']
            s['coordRetrievedAt']=c['retrievedAt']; s['coordRawResponseFile']=c['rawResponseFile']
            s['region']={'country':'中国','province':'云南省','prefecture':s['prefecture'],'county':s['county']}
            s['exactEntrance']=False
            s['entranceNote']='代表点为 OSM 片区/设施/峰顶等代表点，不是精确检票口；不用于米级导航。' if s.get('largeArea') else '代表点为 OSM 景点/建筑群点位，不宣称米级测绘精度；入口以现场为准。'
            s['photo']={'file':None,'usageConfirmed':False,'checked':False,'checkedScope':None,'licenseWarning':WARN,'author':None,'sourcePage':None,'license':None,'note':'阶段2仅预留字段，尚未下载或核验照片；阶段3补齐真实照片后更新。'}
            s['licenceWarning']=WARN
            s['sources']=list(s.get('sources',[]))
            for src in s['sources']: src['type']='official/reference'
            s['sources'].append({'title':'OpenStreetMap 对象页（坐标代表点）','publisher':'OpenStreetMap contributors (ODbL)','url':c['sourcePage'],'type':'coordinate'})
            s['sources'].append({'title':'Nominatim 坐标查询记录','publisher':'OpenStreetMap Nominatim','url':c['sourceUrl'],'type':'coordinate-query'})
            stations.append(s)
        else:
            print('WARN no coordinate for',s['id'])
ids=[s['id'] for s in stations]
missing=[k for k in cmap if k not in ids]
if missing: print('MISSING stations for coords',missing)
out={'schemaVersion':1,'province':'云南省','provinceId':'yunnan','generatedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'stationCount':len(stations),'coordinateCrs':'WGS-84 (EPSG:4326)','defaultLicenceWarning':WARN,'photoPolicy':'阶段2无照片。usageConfirmed:false 表示未确认开放许可；checked:false 表示尚未完成视觉/地点/元数据核验；checkedScope:null。公开再利用须获得权利人许可。','practicalPolicy':'ticket/booking/hours 均为动态参考信息，以官方当日公告为准；不构成价格或开放承诺。','stations':stations}
json.dump(out,open(os.path.join(DATA,'attractions.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('merged stations',len(stations),'ids',ids)
print('unique prefectures',len(set(p.strip() for s in stations for p in s['prefecture'].split('/'))),'kindGroups',len(set(s['objectKindGroup'] for s in stations)))
