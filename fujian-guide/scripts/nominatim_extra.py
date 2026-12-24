import json, urllib.parse, urllib.request, time, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HD={'User-Agent':'FujianGuideGeoInput/1.0 (independent offline educational 3D map)'}
QS={'wuyi':['天游峰','Tianyou Peak Wuyi','九曲溪 武夷山'],'qingyuanshan':['老君岩 泉州','Laojun Rock Quanzhou'],'dajinhu':['甘露岩寺 泰宁','金湖 泰宁'],'guanzhaishan':['石门湖 连城','冠豸山风景区 连城']}
out={}
for sid,qs in QS.items():
  out[sid]=[]
  for q in qs:
    url='https://nominatim.openstreetmap.org/search?format=jsonv2&limit=4&accept-language=zh-CN&q='+urllib.parse.quote(q)
    try:
      with urllib.request.urlopen(urllib.request.Request(url,headers=HD),timeout=40) as r: arr=json.loads(r.read())
      for h in arr: out[sid].append({'query':q,'name':h.get('display_name'),'lat':float(h['lat']),'lon':float(h['lon']),'type':h.get('type')})
      print(sid,q,[(round(float(h['lat']),4),round(float(h['lon']),4),h['display_name'][:48]) for h in arr[:3]],flush=True)
    except Exception as e: print('ERR',sid,q,e,flush=True)
    time.sleep(1.3)
json.dump(out,open(os.path.join(ROOT,'research','nominatim-extra.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)