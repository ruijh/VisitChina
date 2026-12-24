# -*- coding: utf-8 -*-
from pathlib import Path
import sys,urllib.parse,requests,hashlib,io
from PIL import Image
root=Path(__file__).resolve().parents[1]
n='Badaling China Great-Wall-of-China-01.jpg'; quoted=urllib.parse.quote(n)
urls=['https://commons.wikimedia.org/w/index.php?title=Special:Redirect/file/'+quoted+'&width=960','https://commons.wikimedia.org/wiki/Special:Redirect/file/'+quoted+'?width=960','https://api.wikimedia.org/core/v1/commons/file/File:'+quoted]
s=requests.Session();s.headers['User-Agent']='BeijingGuideOfflineMap/1.0 (educational map asset research; https://commons.wikimedia.org/wiki/User:BeijingOfflineMapResearch)'
for u in urls:
 try:
  r=s.get(u,timeout=60);print(r.status_code,len(r.content),r.url,r.headers.get('Content-Type'),r.text[:100] if 'text/' in r.headers.get('Content-Type','') else '')
  if r.status_code==200:
   (root/'research'/'wiki-download-test.bin').write_bytes(r.content)
   if r.headers.get('Content-Type','').startswith('image/'):print(Image.open(io.BytesIO(r.content)).size)
 except Exception as e:print(repr(e))
