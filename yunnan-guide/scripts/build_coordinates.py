# -*- coding: utf-8 -*-
"""Build research/coordinates.json from saved Nominatim responses."""
import os, json, time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOM=os.path.join(ROOT,'research','nominatim')
SEL=[
 ('shilin','石林风景区','shilin',0,'景点面/保护区代表点','OSM 面要素代表点，约 50–300 m；用于片区定位，不是检票口或导航终点'),
 ('dianchi','滇池','dianchi',0,'湖泊中心代表点','OSM 湖体面中心，约 1–3 km；仅代表湖体位置，不是岸上入口、码头或导航点'),
 ('xishan-longmen','西山龙门','xishan_b',0,'景点点','OSM 景点点，约 10–50 m；景区入口与游线以现场为准'),
 ('dali-ancient-city','大理古城','dali_city',0,'古城片区代表点','OSM 古城片区/主题区中心，约 50–200 m；代表古城范围，不是某一城门'),
 ('three-pagodas','崇圣寺三塔','three_pagodas',0,'景点/建筑群点','OSM 景点点，约 10–50 m；代表三塔建筑群，不宣称米级测绘精度'),
 ('erhai','洱海','erhai',0,'湖泊中心代表点','OSM 湖体面中心，约 1–5 km；仅示意湖体，不是码头、入口或导航终点'),
 ('lijiang-ancient-city','丽江古城','lijiang_city',0,'古城片区代表点','OSM 古城片区中心，约 100–300 m；代表古城范围，不是单一入口'),
 ('jade-dragon-snow-mountain','玉龙雪山','yulong',0,'山峰峰顶代表点','OSM 山峰点（主峰），约 20–100 m；代表山体而非游客中心/索道站'),
 ('shuhe-ancient-town','束河古镇','shuhe',0,'古镇景点点','OSM 景点点，约 10–50 m；代表古镇核心区'),
 ('tiger-leaping-gorge','虎跳峡','tiger',0,'峡谷景点点','OSM 景点点（香格里拉侧），约 20–100 m；峡谷跨丽江/香格里拉，入口与游线分段以官方为准'),
 ('lugu-lake','泸沽湖','lugu_daluoshui2',0,'云南侧码头代表点','OSM 码头点（大洛水码头，宁蒗县），约 10–50 m；泸沽湖跨云南四川，本点仅代表云南侧集散地'),
 ('songzanlin-monastery','噶丹·松赞林寺','songzanlin',0,'寺院点','OSM 宗教场所点，约 10–50 m；代表寺院建筑群'),
 ('meili-snow-mountain','梅里雪山','meili',0,'山峰峰顶代表点','OSM 山峰点（卡瓦格博峰），约 20–100 m；代表山体而非飞来寺观景台或入口'),
 ('yuanyang-rice-terraces','元阳哈尼梯田','yuanyang_duoyishu',0,'观景台代表点','OSM 景点点（多依树梯田），约 20–100 m；代表核心片区，非整个遗产区几何中心'),
 ('jianshui-ancient-city','建水古城','jianshui',0,'古城片区代表点','OSM 古城片区中心，约 50–200 m；代表古城范围，不是朝阳楼单点'),
 ('puzhehei','普者黑','puzhehei',1,'景区核心村落代表点','OSM 村落点（普者黑村），约 50–200 m；代表景区核心村落，不是游客中心或码头'),
 ('tengchong-rehai','腾冲热海','rehai',1,'景区面代表点','OSM 景区面中心，约 100–300 m；代表景区范围，不是检票口'),
 ('xishuangbanna-tropical-botanical-garden','中国科学院西双版纳热带植物园','botanical',0,'园区面代表点','OSM 园区面中心，约 100–500 m；园区范围大，不代表西门/东门或具体专类园'),
 ('fuxian-lake','抚仙湖','fuxian',0,'湖泊中心代表点','OSM 湖体面中心，约 1–5 km；仅示意湖体，不是岸上入口、沙滩或导航点'),
 ('yuanmou-earth-forest','元谋土林','tulin_scenic',0,'景点点','OSM 景点点（元谋土林风景区/物茂片区），约 20–100 m；景区含多片区，以官方入口为准')
]
out={'generatedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'provider':'OpenStreetMap via Nominatim (ODbL 1.0)','crs':'WGS-84 (EPSG:4326)','note':'Coordinates are OSM representative points, not surveyed navigation coordinates; lake centroids and summit points are explicitly non-entrance/non-navigation.','stations':[]}
for sid,name,key,idx,ptype,note in SEL:
    raw=json.load(open(os.path.join(NOM,key+'.json'),encoding='utf-8')); r=raw['results'][idx]
    otype,oid=str(r.get('osm_type')),str(r.get('osm_id'))
    kindmap={'node':'node','way':'way','relation':'relation'}
    osmurl='https://www.openstreetmap.org/%s/%s'%(otype,oid) if otype in kindmap else None
    out['stations'].append({'id':sid,'name':name,'lat':round(float(r['lat']),6),'lon':round(float(r['lon']),6),'source':'OpenStreetMap via Nominatim','sourceUrl':raw['url'],'sourcePage':osmurl,'osmType':otype,'osmId':oid,'displayName':r.get('display_name'),'osmClass':r.get('class'),'osmTypeTag':r.get('type'),'representativePointType':ptype,'precisionNote':note,'retrievedAt':'2026-12-24','rawResponseFile':'research/nominatim/'+key+'.json'})
json.dump(out,open(os.path.join(ROOT,'research','coordinates.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
for s in out['stations']: print(s['id'],s['lat'],s['lon'],s['osmType'],s['osmId'],'|',(s['displayName'] or '')[:35])
