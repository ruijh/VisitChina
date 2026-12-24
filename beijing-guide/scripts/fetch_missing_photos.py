# -*- coding:utf-8 -*-
import requests,sys,urllib.parse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
from PIL import Image
from io import BytesIO
urls=[('beijing_09',"2014.08.17.155256 Prince Gong's Mansion Beijing.jpg"),('beijing_18','Beijing man and Shandingdong man statues in the Zhoukoudian Site Museum.jpg')]
s=requests.Session();s.headers['User-Agent']='BeijingGuideOfflineMap/1.0 educational attribution verification'
for id,title in urls:
 u='https://commons.wikimedia.org/wiki/File:'+urllib.parse.quote(title.replace(' ','_'),safe="():_,&'!$")
 r=s.get(u,timeout=60)
 print(id,r.status_code,len(r.content),r.url, 'ARTICLE',r.text[r.text.find('wgArticleId'):r.text.find('wgArticleId')+30],flush=True)
 (Path(__file__).resolve().parents[1]/'research'/'photos'/'raw-html'/(id+'.html')).write_text(r.text,encoding='utf-8')
 if r.status_code==200:
  i=s.get('https://commons.wikimedia.org/wiki/Special:Redirect/file/'+urllib.parse.quote(title)+'?width=960',timeout=60)
  print('IMAGE',i.status_code,len(i.content),i.url,flush=True)
  if i.status_code==200:
   im=Image.open(BytesIO(i.content));im.load();im.convert('RGB').save(Path(__file__).resolve().parents[1]/'photos'/'final'/(id+'.jpg'),quality=94)
   rec={'id':id,'requested_title':title,'page':u,'url':i.url,'checked':False,'decoded_size':im.size,'error':None}
   import json
   (Path(__file__).resolve().parents[1]/'research'/'photos'/(id+'-source.json')).write_text(json.dumps(rec),encoding='utf-8')
