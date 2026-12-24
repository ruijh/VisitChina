from pathlib import Path
import requests,json
R=Path(__file__).resolve().parents[1]
u='https://thumb.wikimedia.org/wikimedia/commons/thumb/3/37/%E6%9D%A8%E6%9F%B3%E9%9D%92%E5%8F%A4%E9%95%87%E7%89%8C%E5%9D%8A.jpg/960px-%E6%9D%A8%E6%9F%B3%E9D%92%E5%8F%A4%E9%95%87%E7%89%8C%E5%9D%8A.jpg'
h={'User-Agent':'TianjinOfflineGuide/1.0 (photographic provenance)'}
r=requests.get(u,headers=h,timeout=60)
print(r.status_code,len(r.content))
if r.status_code==200 and len(r.content)>1000:
 (R/'photos/candidates/tianjin_20.jpg').write_bytes(r.content)
p={'action':'query','prop':'imageinfo','iiprop':'url|extmetadata|size','iiurlwidth':'960','format':'json','formatversion':'2','titles':'File:Tianjin Binhai Library 3.jpg|File:杨柳青古镇牌坊.jpg'}
m=requests.get('https://commons.wikimedia.org/w/api.php',params=p,headers=h,timeout=60)
print('metadata',m.status_code)
(R/'photos/last-two.json').write_text(m.text,encoding='utf-8')
