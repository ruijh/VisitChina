# -*- coding: utf-8 -*-
"""Search Wikimedia Commons for real photo candidates (metadata only here)."""
import requests, json, time, re, html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'data/photos/candidates'; OUT.mkdir(parents=True,exist_ok=True)
S=requests.Session(); S.headers.update({'User-Agent':'Guangdong20StopOfflineMap/1.0 (photo research; independent province project)'})
STATIONS=[
 ('gztower','广州塔','Canton Tower Guangzhou'),
 ('chenjiaci','陈家祠','Chen Clan Ancestral Hall Guangzhou'),
 ('danxiashan','丹霞山','Danxia Mountain Guangdong'),
 ('nanhuasi','南华寺','Nanhua Temple Shaoguan'),
 ('kaiping','开平碉楼与村落','Zilicun Kaiping Diaolou'),
 ('qixingyan','七星岩','Seven Star Crags Zhaoqing'),
 ('dinghushan','鼎湖山','Dinghu Mountain Zhaoqing'),
 ('huizhouxihu','惠州西湖','Huizhou West Lake'),
 ('luofushan','罗浮山','Luofu Mountain Guangdong'),
 ('guangjiqiao','广济桥','Guangji Bridge Chaozhou'),
 ('nanaodao','南澳岛','Nanao Island Shantou'),
 ('zhuhaiyvnv','珠海渔女','Zhuhai Fisher Girl'),
 ('dapengsuocheng','大鹏所城','Dapeng Fortress'),
 ('foshanzumiao','佛山祖庙','Foshan Ancestral Temple'),
 ('lianzhoudixiahe','连州地下河','Lianzhou Underground River'),
 ('meiguangudao','梅关古道','Meiguan Pass'),
 ('wanlvhu','万绿湖','Wanlv Lake'),
 ('taianlou','客家围龙屋·泰安楼','Taian Lou Dabu'),
 ('huguangyan','湖光岩','Huguangyan'),
 ('sunyatsen','孙中山故居','Former Residence of Sun Yat-sen Zhongshan'),
]
def api(params, tries=6):
    last=None
    for att in range(tries):
        try:
            r=S.get('https://commons.wikimedia.org/w/api.php',params=params,timeout=45)
            if r.status_code==200 and r.text.lstrip().startswith('{'):
                return r.json(), {'attempts':att+1,'status':200}
            last='http %s %s'%(r.status_code,r.text[:100].replace('\n',' '))
            time.sleep(6*(att+1))
        except Exception as e:
            last=repr(e); time.sleep(4*(att+1))
    raise RuntimeError(last)
def val(ex,k):
    return html.unescape(html.unescape(str(ex.get(k,{}).get('value','')))).replace('<span class="aution"></span>','').strip()
def search(q, limit=8):
    params={'action':'query','format':'json','generator':'search','gsrsearch':q+' filetype:bitmap','gsrnamespace':6,'gsrlimit':limit,'prop':'imageinfo','iiprop':'url|extmetadata|size|mime','iiurlwidth':960,'iiextmetadatafilter':'ImageDescription|Artist|Credit|LicenseShortName|LicenseUrl|UsageTerms|DateTimeOriginal|GPSLatitude|GPSLongitude|ObjectName','maxlag':'5'}
    j,meta=api(params)
    pages=j.get('query',{}).get('pages',{})
    rows=[]
    for p in sorted(pages.values(), key=lambda x:x.get('index',999)):
        ii=(p.get('imageinfo') or [{}])[0]; ex=ii.get('extmetadata',{})
        rows.append({'title':p.get('title'),'index':p.get('index'),'mime':ii.get('mime'),'width':ii.get('width'),'height':ii.get('height'),'size':ii.get('size'),'thumburl':ii.get('thumburl'),'thumbwidth':ii.get('thumbwidth'),'thumbheight':ii.get('thumbheight'),'url':ii.get('url'),'pageUrl':ii.get('descriptionurl'),'description':val(ex,'ImageDescription'),'artistRaw':ex.get('Artist',{}).get('value',''),'artist':val(ex,'Artist'),'credit':val(ex,'Credit'),'license':val(ex,'LicenseShortName'),'licenseUrl':ex.get('LicenseUrl',{}).get('value',''),'usageTerms':val(ex,'UsageTerms'),'dateTimeOriginal':val(ex,'DateTimeOriginal'),'gps':(val(ex,'GPSLatitude')+' '+val(ex,'GPSLongitude')).strip()})
    return rows, meta
out=[]; rawlog=[]
for sid,name,q in STATIONS:
    try:
        rows,meta=search(q)
        if len([r for r in rows if r['mime']=='image/jpeg' and (r['width'] or 0)>=800])<3:
            time.sleep(3)
            rows2,meta2=search(q.replace(' Guangzhou','').replace(' Guangdong','').replace(' Zhaoqing','').replace(' Shantou','').replace(' Chaozhou',''))
            seen={r['title'] for r in rows}; rows+= [r for r in rows2 if r['title'] not in seen]
            meta['fallback']=meta2
        for i,r in enumerate(rows): r['rank']=i+1
        out.append({'id':sid,'name':name,'query':q,'fetchedAt':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'meta':meta,'candidates':rows})
        print(sid,name,'results',len(rows),'jpeg>=800',sum(1 for r in rows if r['mime']=='image/jpeg' and (r['width'] or 0)>=800),flush=True)
        for r in rows[:5]: print('   ',r['title'],'|',r['width'],'x',r['height'],'|',r['license'],'|',r['artist'][:50],flush=True)
    except Exception as e:
        print('FAIL',sid,repr(e),flush=True); out.append({'id':sid,'name':name,'query':q,'error':repr(e),'candidates':[]})
    (OUT/'search-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    time.sleep(2.6)
print('DONE',sum(len(x.get('candidates',[])) for x in out),flush=True)
