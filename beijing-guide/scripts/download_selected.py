# -*- coding: utf-8 -*-
import json,hashlib,re,html,urllib.parse,time,sys
from pathlib import Path
from io import BytesIO
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
import requests
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research'/'photos';FINAL=ROOT/'photos'/'final'
UA='BeijingGuideOfflineMap/1.0 (educational map asset attribution verification)'
session=requests.Session();session.headers['User-Agent']=UA
def fetch(url):
 print('GET',url,flush=True)
 for attempt in range(4):
  try:
   r=session.get(url,timeout=55)
   if r.status_code==200 and r.content:return r
   if r.status_code==404:return None
   print('HTTP',r.status_code,flush=True)
  except Exception as e:print('REQUEST',str(e)[:150],flush=True)
  time.sleep(attempt+1)
 return None
def plain(txt):
 return re.sub(r's+',' ',re.sub(r'<[^>]+>','',html.unescape(txt or ''))).strip()
def parse_page(text):
 rec={}
 cm=re.search(r'"wgCategories":([[^]]*]),',text)
 if cm:
  try:rec['wikiCategories']=json.loads(cm.group(1))
  except json.JSONDecodeError:pass
 for prefix,field in [('desc','desc'),('aut','artist'),('date','date')]:
  m=re.search(r'<td id="fileinfotpl_'+prefix+r'"[^>]*>[sS]*?</td>s*<td[^>]*>([sS]*?)</td>',text)
  if m:rec[field]=plain(m.group(1))
 if not rec.get('artist'):
  m=re.search(r'"P2093":[{"mainsnak":{"snaktype":"value"[sS]*?"datavalue":{"value":"(.*?)"',text)
  if m:rec['artist']=html.unescape(m.group(1))
 m=re.search(r'<span class="licensetpl_short"[^>]*>([sS]*?)</span>',text)
 if m:rec['license']=plain(m.group(1))
 return rec
candidates=json.loads((ROOT/'photos'/'photo-plan.json').read_text(encoding='utf-8'))
for candidate in candidates:
 sid=candidate['id'];title=candidate['name'];dest=FINAL/(sid+'.jpg');meta=OUT/(sid+'-source.json')
 if meta.exists():
  old=json.loads(meta.read_text(encoding='utf-8'))
  if old.get('requested_title')==title and dest.exists():print('CACHED',sid);continue
 page='https://commons.wikimedia.org/wiki/File:'+urllib.parse.quote(title.replace(' ','_'),safe="():_,&'!$")
 response=fetch(page);entry={'id':sid,'requested_title':title,'page':page,'checked':False}
 if response is None or '"wgArticleId":0' in response.text:entry['error']='file page missing'
 else:
  (OUT/'raw-html').mkdir(exist_ok=True)
  (OUT/'raw-html'/(sid+'.html')).write_text(response.text,encoding='utf-8')
  entry.update(parse_page(response.text))
  url='https://commons.wikimedia.org/wiki/Special:Redirect/file/'+urllib.parse.quote(title)+'?width=960'
  raw=fetch(url)
  if raw is None:entry['error']='JPEG unavailable'
  else:
   try:
    im=Image.open(BytesIO(raw.content));im.load()
    if im.format!='JPEG' or min(im.size)<400:raise ValueError(str(im.format)+' '+str(im.size))
    im.convert('RGB').save(dest,format='JPEG',quality=92,optimize=True)
    entry.update({'file':dest.name,'bytes':dest.stat().st_size,'decoded_size':list(im.size),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'url':raw.url})
   except Exception as e:entry['error']=str(e)
 meta.write_text(json.dumps(entry,ensure_ascii=False,indent=2),encoding='utf-8')
 print(sid,entry.get('file'),entry.get('artist'),entry.get('license'),entry.get('error'),flush=True)
 time.sleep(.5)
