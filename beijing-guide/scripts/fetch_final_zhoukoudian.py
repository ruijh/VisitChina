# -*- coding:utf-8 -*-
import json,sys,urllib.parse,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
import requests
from PIL import Image
from io import BytesIO
R=Path(__file__).resolve().parents[1];id='beijing_18';title='20220104 Peking and Shandingdong man statues in the Zhoukoudian Site Museum.jpg';p='https://commons.wikimedia.org/wiki/File:'+urllib.parse.quote(title.replace(' ','_'),safe="():_,&'!$");s=requests.Session();s.headers['User-Agent']='BeijingGuideOfflineMap/1.0 educational attribution research';r=s.get(p,timeout=60);print('PAGE',r.status_code,len(r.content),flush=True);(R/'research/photos/raw-html'/(id+'.html')).write_text(r.text,encoding='utf-8');i=s.get('https://commons.wikimedia.org/wiki/Special:Redirect/file/'+urllib.parse.quote(title)+'?width=960',timeout=60);print('IMAGE',i.status_code,len(i.content),flush=True);im=Image.open(BytesIO(i.content));im.load();dest=R/'photos/final'/(id+'.jpg');im.convert('RGB').save(dest,quality=94);record={'id':id,'requested_title':title,'page':p,'specificObject':'2022周口店遗址博物馆内北京人与山顶洞人塑像，非遗址洞口','url':i.url,'checked':False,'decoded_size':im.size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()};(R/'research/photos'/(id+'-source.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
