# -*- coding: utf-8 -*-
"""Commons file HTML -> page-referenced thumbnail -> decoded JPEG + original metadata.
Candidates are only verified after independent relevance / visual / metadata checks.
"""
import sys,json,re,html,hashlib,urllib.parse,time
from pathlib import Path
from io import BytesIO
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
import requests
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]; RESEARCH=ROOT/'research'/'photos';RESEARCH.mkdir(exist_ok=True)
NAMES=[
('beijing_01','Meridian Gate (Forbidden City) 2015 August.jpg'),
('beijing_02','Badaling China Great-Wall-of-China-01.jpg'),
('beijing_03','Mutianyu Great Wall (6222519140).jpg'),
('beijing_04','2014.08.27.135520 Paiyun Dian Foxiang Ge Summer Palace Beijing.jpg'),
('beijing_05','Hall of Prayer for Good Harvests.JPG'),
('beijing_06','Tiananmen Square, Beijing, China.jpg'),
('beijing_07','Jingshan (Coal Hill) Wanchun Pavilion & Qiwang Tower (9869087934).jpg'),
('beijing_08','White Pagoda in Beihai Park.JPG'),
('beijing_09','Prince Kung Mansion (6214567804).jpg'),
('beijing_10','Lama Temple (Yonghegong) (6270920521).jpg'),
('beijing_11','National Museum of China (6214401722).jpg'),
('beijing_12','Capital Museum (6214490483).jpg'),
('beijing_13','Dashuifa (6214226814).jpg'),
('beijing_14','Fragrant Hills (6214403122).jpg'),
('beijing_15','Beijing national stadium (119651686).jpg'),
('beijing_16','Dingling (6214391108).jpg'),
('beijing_17','Juyongguan Great Wall (6214477096).jpg'),
('beijing_18','Peking Man Site Museum (6214390328).jpg'),
('beijing_19','Gubei Water Town (6214285032).jpg'),
('beijing_20','The Grand Canal Museum of Beijing (20240704132834).jpg')]
S=requests.Session();S.headers['User-Agent']='BeijingGuideOfflineMap/1.0 (educational map asset research; https://commons.wikimedia.org/wiki/User:BeijingOfflineMapResearch)'
def get(url):
 for i in range(4):
  try:
   r=S.get(url,timeout=65)
   if r.status_code==200 and r.content:return r
   print('HTTP',r.status_code,url,flush=True)
   if r.status_code in (404,410):return None
  except Exception as e:print(type(e).__name__,str(e)[:160],flush=True)
  time.sleep(2**i+2)
 return None
def clean(s):return re.sub(r's+',' ',re.sub('<[^>]*>','',html.unescape(s or ''))).strip()
for sid,name in NAMES:
 if (RESEARCH/(sid+'-metadata.json')).is_file() and (ROOT/'photos'/'final'/(sid+'.jpg')).is_file():continue
 page='https://commons.wikimedia.org/wiki/File:'+urllib.parse.quote(name.replace(' ','_'),safe='():_,&')
 r=get(page)
 rec={'id':sid,'requested_title':name,'page':page,'checked':False}
 if not r:rec['error']='file page unavailable or missing'
 else:
  text=r.text;rec.update({'wikiCategories':[], 'httpStatus':r.status_code})
  if '"wgArticleId":0' in text:rec['error']='Commons file not found'
  else:
   m=re.search(r'"wgCategories":([.*?]),',text)
   if m:
    try:rec['wikiCategories']=json.loads(m.group(1))
    except:pass
   orig=re.search(r'(?:fullMedia|fullImageLink)[sS]{0,2000}?href="([^"]+)"',text)
   if not orig:orig=re.search(r'<meta property="og:image" content="([^"]+)"',text)
   rec['original_url']=html.unescape(orig.group(1)) if orig else None
   thumb='https://commons.wikimedia.org/w/index.php?title=Special:Redirect/file/'+urllib.parse.quote(name)+'&width=960'
   img=get(thumb)
   if not img:rec['error']='thumbnail download failed'
   else:
    try:
     im=Image.open(BytesIO(img.content));im.load()
     if im.format!='JPEG' or min(im.size)<399:raise ValueError('not photo JPEG or too small '+str(im.size))
     if im.mode!='RGB':im=im.convert('RGB')
     p=ROOT/'photos'/'final'/(sid+'.jpg');im.save(p,quality=90,optimize=True);raw=p.read_bytes()
     rec.update({'file':p.name,'decoded_size':list(im.size),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'url':img.url,'exif':{str(k):str(v)[:500] for k,v in im.getexif().items()}})
    except Exception as e:rec['error']='decode failed '+str(e)
   rec['raw_html']= 'photos/raw-html/'+sid+'.html'
   (RESEARCH/'raw-html').mkdir(exist_ok=True);(RESEARCH/'raw-html'/(sid+'.html')).write_text(text,encoding='utf-8')
 (RESEARCH/(sid+'-metadata.json')).write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf-8')
 print(sid,'OK' if rec.get('file') else 'FAILED',rec.get('error',''),rec.get('decoded_size'),flush=True)
 time.sleep(.8)
print('finished',len(NAMES),flush=True)
