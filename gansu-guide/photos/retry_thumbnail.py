# -*- coding: utf-8 -*-
import urllib.request,pathlib,time
from PIL import Image
urls={
 'yangguan':'https://upload.wikimedia.org/wikipedia/commons/thumb/7/7a/Yangguan.jpg/960px-Yangguan.jpg',
 'gansu_museum':'https://upload.wikimedia.org/wikipedia/commons/thumb/1/16/New_Exhibition_Building_of_the_Gansu_Provincial_Museum.jpg/960px-New_Exhibition_Building_of_the_Gansu_Provincial_Museum.jpg',
 'yangguan2':'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a7/Yangguan_Beacon_Tower_%2820230917162331%29.jpg/640px-Yangguan_Beacon_Tower_%2820230917162331%29.jpg'
}
for id,u in urls.items():
 path=pathlib.Path('photos/candidates')/('yangguan' if id.startswith('yangguan') else id)/(id+'.jpg')
 path.parent.mkdir(parents=True,exist_ok=True)
 print('GET',id,flush=True)
 try:
  prefix=urllib.request.ProxyHandler({})
  with urllib.request.build_opener(prefix).open(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60) as f:b=f.read()
  path.write_bytes(b)
  with Image.open(path) as im:im.load();print(id,im.size,flush=True)
 except Exception as e:print('ERROR',id,str(e),flush=True)
 time.sleep(10)
