# -*- coding: utf-8 -*-
import json,re,time,urllib.request
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent
UA='Mozilla/5.0 gansu-guide-photo-research'
S={'mogao':['Dunhuang Mogao Ku 2013.12.31 12-30-18.jpg'], 'mingsha':['Crescent Lake from the Singing Sand Dunes (20230918101214).jpg'], 'yangguan':['Yangguan.jpg'], 'yumen':['Yumenguan.jpg'], 'yadan':['Dunhuang Yardang National Geopark 2.JPG'], 'jiayuguan':['JiayuguanFort.jpg'], 'zhangye':['Zhangye Danxia.JPG'], 'mati':['Matisi Gisela-Brantl 18.JPG'], 'zhangye_dafo':['Zhangye Dafo Si 2014.01.02 15-26-54.jpg','Zhangye Dafo Si 2014.01.02 15-19-59.jpg'], 'wuwei_leitai':['Wuwei Leitai 2013.12.30 14-53-10.jpg','Wuwei Leitai 2013.12.30 14-55-41.jpg'], 'tiantishan':['Tiantishan Grotto Budda.jpg'], 'yellow_stone':['黄河石林国家地质公园.jpg'], 'bingling':['Bingling Temple 02.jpg'], 'gansu_museum':['New Exhibition Building of the Gansu Provincial Museum.jpg'], 'yellow_river':['20120730甘肃兰州黄河岸边中山桥附近黄河母亲雕塑全景1 - panoramio.jpg','20120730甘肃兰州黄河岸边中山桥附近黄河母亲雕塑3 - panoramio.jpg'], 'maiji':['Majishan entire hill 20090226.jpg'], 'kongtong':['Kongtongshan banner.jpg','崆峒山.jpg'], 'guan_egou':[], 'labrang':['Labrang01.jpg'], 'zhagana':['202609 Zhagana Scenic Area 49.jpg','202609 Zhagana Scenic Area 95.jpg','202609 Zhagana Scenic Area 133.jpg']}
def clean(s):
 return ' '.join(re.sub('<[^>]*>',' ',s or '').split())
def download(url,p):
 if p.exists():return True
 for i in range(3):
  try:
   req=urllib.request.Request(url,headers={'User-Agent':UA})
   with urllib.request.urlopen(req,timeout=80) as r:data=r.read()
   p.write_bytes(data)
   with Image.open(p) as im:
    im.load(); print('OK',p.name,im.size,flush=True)
   return True
  except Exception as e:
   print('RETRY',i+1,str(e),flush=True);time.sleep(2+i*2)
   if p.exists():p.unlink()
 return False
def main():
 pages=list(json.loads((ROOT/'commons-meta-raw.json').read_text(encoding='utf-8'))['query']['pages'])
 pages+=list(json.loads((ROOT/'extra-meta-raw.json').read_text(encoding='utf-8'))['query']['pages'])
 data={p['title'].removeprefix('File:'):p.get('imageinfo',[{}])[0] for p in pages}
 store=json.loads((ROOT/'candidates.json').read_text(encoding='utf-8')) if (ROOT/'candidates.json').exists() else {'items':{}}
 for sid,files in S.items():
  arr=store['items'].setdefault(sid,[])
  (ROOT/'candidates'/sid).mkdir(parents=True,exist_ok=True)
  for title in files:
   ii=data.get(title)
   if not ii:
    print('NO META',title);continue
   em=ii.get('extmetadata',{});v=lambda k:clean(em.get(k,{}).get('value',''))
   item={'page':ii.get('descriptionurl',''),'title':'File:'+title,'width':ii.get('width'),'height':ii.get('height'),'artist':v('Artist'),'license':v('LicenseShortName') or '授权情况未确认','license_url':em.get('LicenseUrl',{}).get('value',''),'desc':v('ImageDescription'),'url':ii.get('thumburl') or ii.get('url'),'original':ii.get('url'),'camera_lat':em.get('GPSLatitude',{}).get('value'),'camera_lng':em.get('GPSLongitude',{}).get('value')}
   dest=ROOT/'candidates'/sid/(re.sub('[^A-Za-z0-9_-]+','_',title.rsplit('.',1)[0])[-60:]+'.jpg')
   if download(item['url'],dest):
    item['local_candidate']=str(dest.relative_to(ROOT)).replace('\\','/')
    old=next((a for a in arr if a['title']==item['title']),None)
    if old:old.update(item)
    else:arr.append(item)
   else:arr.append(item)
   time.sleep(.5)
  (ROOT/'candidates.json').write_text(json.dumps(store,ensure_ascii=False,indent=2),encoding='utf-8')
 guan={'page':'https://www.gogansu.com/2024-12/10/c_1052022.htm','title':"Winter wonderland: The enchanting beauty of Guan'egou",'artist':'gogansu.com（页面仅注明供图，未见具体拍摄者）','license':'授权情况未确认','license_url':'','desc':'Winter in Guan’egou Scenic Area, Longnan, Gansu; [Photo provided to gogansu.com]','original':'https://subsites.chinadaily.com.cn/gansu/att/20241210/1733820656577087532.jpg','url':'https://subsites.chinadaily.com.cn/gansu/att/20241210/1733820656577087532.jpg'}
 if download(guan['url'],ROOT/'candidates'/'guan_egou'/'official.jpg'):
  guan['local_candidate']='candidates/guan_egou/official.jpg'
 store['items']['guan_egou'].append(guan)
 (ROOT/'candidates.json').write_text(json.dumps(store,ensure_ascii=False,indent=2),encoding='utf-8')
 print('DONE',flush=True)
if __name__=='__main__':main()
