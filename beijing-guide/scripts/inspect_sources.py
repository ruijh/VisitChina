# -*- coding: utf-8 -*-
"""Low-rate provenance capture for real, already selected Beijing subjects."""
import json,re,sys,time
from pathlib import Path
from urllib.parse import unquote,urlparse,quote
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
import requests
R=Path(__file__).resolve().parents[1];P=R/'research'
S=requests.Session();S.headers['User-Agent']='BeijingGuideOfflineMap/1.0 (educational map asset research; https://commons.wikimedia.org/wiki/User:BeijingOfflineMapResearch)'
urls=[
('meridian','https://commons.wikimedia.org/wiki/Category:Meridian_Gate_(Forbidden_City)'),
('badaling','https://commons.wikimedia.org/wiki/Category:Great_Wall_of_China_in_Badaling'),
('mutianyu','https://commons.wikimedia.org/wiki/Category:Great_Wall_of_China_at_Mutianyu'),
('incense','https://commons.wikimedia.org/wiki/Category:Tower_of_Buddhist_Incense'),
('harvest','https://commons.wikimedia.org/wiki/Category:Hall_of_Prayer_for_Good_Harvests'),
('square','https://commons.wikimedia.org/wiki/Category:Tiananmen_Square'),
('wanchun','https://commons.wikimedia.org/wiki/Category:Wanchun_Pavilion_(Jingshan)'),
('dagoba','https://commons.wikimedia.org/wiki/Category:White_Dagoba_(Beihai_Park)'),
('gong','https://commons.wikimedia.org/wiki/Category:Prince_Gong_Mansion'),
('lama','https://commons.wikimedia.org/wiki/Category:Yonghe_Temple'),
('national','https://commons.wikimedia.org/wiki/Category:National_Museum_of_China'),
('capital','https://commons.wikimedia.org/wiki/Category:Capital_Museum'),
('dashuifa','https://commons.wikimedia.org/wiki/Category:Dashuifa_遗址'),
('xianglu','https://commons.wikimedia.org/wiki/Category:Xianglu_Peak'),
('bird','https://commons.wikimedia.org/wiki/Category:Beijing_National_Stadium'),
('dingling','https://commons.wikimedia.org/wiki/Category:Dingling_Tomb_of_the_Ming_Dynasty'),
('juyong','https://commons.wikimedia.org/wiki/Category:Great_Wall_of_China_at_Juyongguan'),
('zhoukoudian','https://commons.wikimedia.org/wiki/Category:Peking_Man_Museum'),
('gubei','https://commons.wikimedia.org/wiki/Category:Gubei_Water_Town'),
('canal','https://commons.wikimedia.org/wiki/Category:Grand_Canal_Museum_of_Beijing')]
out=[]
for key,url in urls:
 try:
  r=S.get(url,timeout=55); text=r.text
  (P/'categories').mkdir(exist_ok=True);(P/'categories'/(key+'.html')).write_text(text,encoding='utf-8')
  matches=re.findall(r'wgKartographerLiveData.*?Feature","geometry":{"coordinates":[([0-9.]+),([0-9.]+)],"type":"Point"',text)
  if not matches:matches=re.findall(r'Feature","geometry":{"type":"Point","coordinates":[([0-9.]+),([0-9.]+)]',text)
  files=[unquote(x).replace('_',' ') for x in re.findall(r'/wiki/((?:File%3A|File:)[^"?]+)',text)]
  seen=[]
  for x in files:
   x=x.replace('File:','')
   if x.lower().endswith(('.jpg','.jpeg')) and x not in seen:seen.append(x)
  print(key,r.status_code,'point',matches,'files',seen[:70],flush=True)
  out.append({'subject':key,'category_url':url,'coordinates':matches,'file_candidates':seen[:200]})
 except Exception as e:print(key,'FAILED',str(e),flush=True)
 time.sleep(.65)
(P/'source-category-evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
