import json
import urllib.request
import urllib.parse
from pathlib import Path
from PIL import Image
root=Path('E:/3D地图/hubei-guide')
base=root/'photos'
filename='File:长江三峡最美的地方-三峡人家.jpg'
params={'action':'query','format':'json','prop':'imageinfo','titles':filename,'iiprop':'url|extmetadata|size'}
url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params)
request=urllib.request.Request(url,headers={'User-Agent':'MCodeTravelMap/1.0 (offline travel map; verified attribution)'})
try:
    data=json.load(urllib.request.urlopen(request,timeout=35))
    (base/'sanyou-clear-metadata.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    item=next(iter(data['query']['pages'].values()))['imageinfo'][0]
    request=urllib.request.Request(item['url'],headers={'User-Agent':'MCodeTravelMap/1.0'})
    image=urllib.request.urlopen(request,timeout=45).read()
    (base/'sanyou-clear.jpg').write_bytes(image)
    print('bytes',len(image),'pixels',Image.open(base/'sanyou-clear.jpg').size)
    print(json.dumps(item,ensure_ascii=False))
except Exception as e:
    print(type(e).__name__,str(e))
