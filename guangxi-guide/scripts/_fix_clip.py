import json,os
R=r'E:\3D地图\guangxi-guide'
O=os.path.join(R,'data','geo','osm')
dec=json.load(open(os.path.join(O,'decode-summary.json'),encoding='utf-8'))
rep=json.load(open(os.path.join(O,'clip-report.json'),encoding='utf-8'))
for k,v in dec['layers'].items():
    if k in rep['layers']: rep['layers'][k]['decoded']=v['decoded']
json.dump(rep,open(os.path.join(O,'clip-report.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=2)
pl=json.load(open(os.path.join(O,'clipped','place.geojson'),encoding='utf-8'))['features']
for nm in ['南宁市','柳州市','桂林市','梧州市','北海市','防城港市','钦州市','贵港市','玉林市','百色市','贺州市','河池市','来宾市','崇左市']:
    rows=[(round(x['lng'],4),round(x['lat'],4),x['class']) for x in pl if x['name']==nm][:2]
    print(nm,rows)
print({k:v['decoded'] for k,v in rep['layers'].items()})
