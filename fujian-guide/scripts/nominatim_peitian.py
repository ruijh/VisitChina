import json, urllib.parse, urllib.request, time, os
HD={'User-Agent':'FujianGuideGeoInput/1.0 (independent offline educational 3D map)'}
for q in ['培田古村 连城','Peitian Village Liancheng','培田村 宣和']:
  url='https://nominatim.openstreetmap.org/search?format=jsonv2&limit=4&accept-language=zh-CN&q='+urllib.parse.quote(q)
  try:
    with urllib.request.urlopen(urllib.request.Request(url,headers=HD),timeout=40) as r: arr=json.loads(r.read())
    print(q,[(h['lat'],h['lon'],h['type'],h['display_name'][:70]) for h in arr],flush=True)
    if arr: json.dump({'query':q,'hits':[{'lat':float(h['lat']),'lon':float(h['lon']),'name':h['display_name'],'type':h.get('type')} for h in arr]},open(os.path.join(r'E:\\3D地图\\fujian-guide','research','nominatim-peitian.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1); break
  except Exception as e: print('ERR',q,e,flush=True)
  time.sleep(1.4)