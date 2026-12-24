# -*- coding: utf-8 -*-
import json,requests
from pathlib import Path
url='https://btrfs.openfreemap.com/areas/planet/20261220_080001_pt/tiles.pmtiles'
r=requests.get(url,headers={'Range':'bytes=0-131071','User-Agent':'BeijingOfflineMap/1.0','Accept-Encoding':'identity'},timeout=80)
print(r.status_code,len(r.content),r.headers.get('Content-Range'),r.headers.get('Content-Encoding'))
p=Path(__file__).resolve().parents[1]/'data'/'geo'/'ofm-header.bin';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(r.content)
print(r.content[:16])
