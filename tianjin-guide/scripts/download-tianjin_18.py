import requests
from pathlib import Path
u="https://thumb.wikimedia.org/wikipedia/commons/thumb/c/ce/National_Maritime_Museum_of_China_20211002.jpg/960px-National_Maritime_Museum_of_China_20211002.jpg"
r=requests.get(u,headers={'User-Agent':'TianjinOfflineGuide/1.0 (photographic provenance)'},timeout=80)
r.raise_for_status()
if not r.content:raise ValueError('zero bytes')
Path(r'E:\3D地图\tianjin-guide\photos\candidates\tianjin_18.jpg').write_bytes(r.content)
print(r.status_code,len(r.content))
