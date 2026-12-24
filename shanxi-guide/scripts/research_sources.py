# -*- coding: utf-8 -*-
"""Download Shanxi-only primary metadata. No media or location substitution."""
from pathlib import Path
import concurrent.futures, json, re, time, urllib.parse, urllib.request
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research'
SITES=[
('shanxi_01','Rishengchang Pingyao','日昇昌'),
('shanxi_02','Cave 20 Yungang Grottoes','云冈石窟第20窟'),
('shanxi_03','Xiantong Temple Mount Wutai','五台山显通寺'),
('shanxi_04','Pagoda of Fogong Temple','应县木塔'),
('shanxi_05','Hanging Temple Shanxi','悬空寺'),
('shanxi_06','Shengmu Hall Jinci','晋祠圣母殿'),
('shanxi_07','Qiao Family Compound','乔家大院'),
('shanxi_08','Wang Family Compound Shanxi','王家大院'),
('shanxi_09','Yanmen Pass','雁门关'),
('shanxi_10','Hukou Waterfall Shanxi','山西壶口瀑布'),
('shanxi_11','Hongdong Dahuaishu','洪洞大槐树'),
('shanxi_12','Haizhou Guandi Temple','解州关帝庙'),
('shanxi_13','Yongle Palace','永乐宫'),
('shanxi_14','Pujiu Temple Shanxi','普救寺'),
('shanxi_15','House of the Huangcheng Chancellor','皇城相府'),
('shanxi_16','Baquan Gorge Shanxi','太行山大峡谷八泉峡'),
('shanxi_17','Mianshan Shanxi','绵山风景区'),
('shanxi_18','Mount Heng Shanxi','恒山'),
('shanxi_19','Foguang Temple','佛光寺'),
('shanxi_20','Nanchan Temple Shanxi','南禅寺')]
def get(url, retries=3):
    last=None
    for attempt in range(retries):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'ShanxiOfflineMapResearch/1.0 (source verification)'})
            with urllib.request.urlopen(req,timeout=75) as r:return r.read()
        except Exception as e:
            last=e;time.sleep(3+attempt*4)
    raise last
def api(base,params):return json.loads(get(base+'?'+urllib.parse.urlencode(params)))
def strip(s):return re.sub('<[^>]+>',' ',str(s or '')).replace('&quot;','"').replace('&amp;','&').strip()
def commons(row):
    sid,q,cn=row
    try:
        d=api('https://commons.wikimedia.org/w/api.php',{'action':'query','generator':'search','gsrsearch':'File:'+q,'gsrnamespace':6,'gsrlimit':12,'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','format':'json','formatversion':2})
        rows=[]
        for p in d.get('query',{}).get('pages',[]):
            i=(p.get('imageinfo') or [{}])[0];m=i.get('extmetadata') or {}
            if i.get('mime')!='image/jpeg':continue
            rows.append({'title':p.get('title'),'page':i.get('descriptionurl'),'file_url':i.get('url'),'width':i.get('width'),'height':i.get('height'),'description':strip((m.get('ImageDescription') or {}).get('value')),'artist':strip((m.get('Artist') or {}).get('value')),'license':strip((m.get('LicenseShortName') or {}).get('value')),'license_url':strip((m.get('LicenseUrl') or {}).get('value')),'gps':[m.get('GPSLongitude',{}).get('value'),m.get('GPSLatitude',{}).get('value')],'categories':(m.get('Categories') or {}).get('value'),'date':(m.get('DateTimeOriginal') or {}).get('value')})
        raw=OUT/'commons_raw'/f'{sid}.json';raw.parent.mkdir(parents=True,exist_ok=True);raw.write_bytes(json.dumps(d,ensure_ascii=False,indent=2).encode())
        return {'id':sid,'query':q,'candidates':rows}
    except Exception as e:return {'id':sid,'query':q,'error':repr(e),'candidates':[]}
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:rows=list(ex.map(commons,SITES))
    (OUT/'photo_candidates.json').write_text(json.dumps({'license_note':'仅候选；未经画面核验不得登记checked。','items':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    for r in rows:
        print(r['id'],r.get('error','OK'),len(r['candidates']))
        for i,p in enumerate(r['candidates'][:5]):print(' ',i,p['title'],'|',p['description'][:100],'|',p['license'])