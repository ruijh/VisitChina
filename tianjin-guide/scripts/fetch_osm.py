# -*- coding: utf-8 -*-
"""Fetch named Tianjin OSM elements, no approximated coordinates or guessed fallbacks."""
from pathlib import Path
import json,time,requests
R=Path(__file__).resolve().parents[1]
names=['天津之眼','古文化街','民园广场','瓷房子','意大利风情区','马可波罗广场','津湾广场','世纪钟','解放桥','天津博物馆','周恩来邓颖超纪念馆','天津水上公园','天津广播电视塔','盘山','黄崖关长城','独乐寺','蓟州溶洞','大沽口炮台遗址','大沽口炮台','国家海洋博物馆','滨海新区图书馆','天津滨海图书馆','杨柳青古镇','石家大院','杨柳青镇']
parts=[f'nwr["name"="{n}"](38.55,116.7,40.35,118.15)' for n in names]
q='[out:json][timeout:75];('+';'.join(parts)+';);out center tags;'
(R/'research/osm-query.txt').write_text(q,encoding='utf-8')
last=None
for host in ['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.nchc.org.tw/api/interpreter']:
 try:
  r=requests.post(host,data={'data':q},headers={'User-Agent':'TianjinGuide/1.0'},timeout=90)
  r.raise_for_status();data=r.json()
  if data.get('elements') is None:raise ValueError('No OSM elements')
  (R/'research/osm-pois.json').write_text(json.dumps({'endpoint':host,'query':q,'response':data},ensure_ascii=False,indent=2),encoding='utf-8')
  for x in data['elements']:
   print(x['type'],x['id'],x.get('lat',x.get('center',{}).get('lat')),x.get('lon',x.get('center',{}).get('lon')),x.get('tags',{}).get('name'),x.get('tags',{}).get('tourism'),x.get('tags',{}).get('wikipedia'))
  print('VALID ELEMENTS',len(data['elements']))
  break
 except Exception as e:
  last=repr(e);print(host,last)
else:raise SystemExit('No OSM elements retrieved: '+last)
