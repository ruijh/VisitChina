import sys,os,re,json,time,html,hashlib,io,urllib.parse
from pathlib import Path
from datetime import datetime,timezone
import requests
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
R=Path(__file__).resolve().parents[1]
OUT=R/'photos'/'candidates'
UA={'User-Agent':'ChongqingTravelMap/1.0 (offline research photo check; contact: local-research@example.org)'}
API='https://commons.wikimedia.org/w/api.php'
MAX_CAND=3
QUERIES={
'hongyadong':['洪崖洞','Hongya Cave','Hongyadong Chongqing'],
'jiefangbei':['解放碑 重庆','Jiefangbei','Liberation Monument Chongqing'],
'ciqikou':['磁器口古镇','Ciqikou','Ciqikou Ancient Town'],
'liziba':['李子坝','Liziba station','Liziba monorail'],
'changjiangsuodao':['长江索道','Yangtze River Cableway Chongqing','Changjiang Cableway'],
'nanshanyikeshu':['南山一棵树','Yikeshu Chongqing','Nanshan Chongqing'],
'chaotianmen':['朝天门','Chaotianmen','Raffles City Chongqing'],
'sanxiamuseum':['重庆中国三峡博物馆','Three Gorges Museum Chongqing'],
'renmindalitang':['重庆市人民大礼堂','Great Hall of the People Chongqing'],
'huguangguiguan':['湖广会馆 重庆','Huguang Guild Hall','Chongqing Huguang Guild Hall'],
'baigongguan':['白公馆 重庆','Baigongguan','Baigongguan Chongqing'],
'zhazidong':['渣滓洞','Zhazidong','Zhazidong Chongqing'],
'dazushike':['大足石刻','Dazu Rock Carvings','Baodingshan Dazu'],
'wulongtianshengsanqiao':['武隆天生三桥','Wulong Three Natural Bridges','Tiankeng Wulong','Wulong Karst'],
'xiannvshan':['仙女山 武隆','Xiannvshan','Fairy Mountain Chongqing','Wulong grassland'],
'jinfoshan':['金佛山','Jinfo Mountain','Jinfoshan Nanchuan'],
'wushanxiaosanxia':['巫山小三峡','Xiaosanxia','Wushan Lesser Three Gorges'],
'baidicheng':['白帝城','Baidicheng','Qutang Gorge','Kuimen'],
'fengduguicheng':['丰都鬼城','Fengdu Ghost City','Fengdu Chongqing'],
'youyangtaohuayuan':['酉阳桃花源','Taohuayuan Youyang','Youyang Taohuayuan']}
BAD=re.compile(r'\b(map|maps|logo|plan|diagram|chart|poster|stamp|coin|banknote|screenshot)\b',re.I)
def clean(s):
    s=re.sub(r'<[^>]+>',' ',s or '')
    return re.sub(r'\s+',' ',html.unescape(s)).strip()
def api(params):
    p={'action':'query','format':'json','formatversion':2,**params}
    for att in range(4):
        try:
            r=requests.get(API,params=p,headers=UA,timeout=30)
            if r.status_code==429:
                time.sleep(float(r.headers.get('Retry-After','6'))+att*4); continue
            r.raise_for_status(); return r.json()
        except Exception as e:
            if att==3: print('  APIERR',type(e).__name__,str(e)[:80])
            else: time.sleep(3+att*3)
    return None
def meta_of(pg,q):
    ii=(pg.get('imageinfo') or [{}])[0]; em=ii.get('extmetadata') or {}
    def g(k): return clean((em.get(k) or {}).get('value',''))
    return {'title':pg['title'],'query':q,'sourcePage':ii.get('descriptionurl'),
      'originalUrl':ii.get('url'),'thumbUrl':ii.get('thumburl'),'mime':ii.get('mime'),
      'width':ii.get('width'),'height':ii.get('height'),'size':ii.get('size'),
      'thumbWidth':ii.get('thumbwidth'),'thumbHeight':ii.get('thumbheight'),
      'artist':g('Artist') or g('Credit'),'license':g('LicenseShortName'),
      'licenseUrl':g('LicenseUrl'),'usageTerms':g('UsageTerms'),
      'credit':g('Credit'),'description':g('ImageDescription')[:500],
      'dateOriginal':g('DateTimeOriginal'),'categories':g('Categories')[:300]}
def search(q):
    j=api({'generator':'search','gsrsearch':q+' filetype:bitmap','gsrnamespace':6,'gsrlimit':8,
      'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':1600})
    if not j: return []
    pgs=sorted(j.get('query',{}).get('pages',[]),key=lambda x:x.get('index',99))
    out=[]
    for p in pgs:
        m=meta_of(p,q)
        if m['mime']!='image/jpeg' or not m['sourcePage']: continue
        if (m['width'] or 0)<800 or (m['height'] or 0)<500: continue
        if BAD.search(m['title']): continue
        out.append(m)
    return out
def fetch(url):
    for a in range(3):
        try:
            r=requests.get(url,headers={**UA,'Accept':'image/jpeg,image/*;q=0.8,*/*;q=0.5'},timeout=50)
            ct=r.headers.get('Content-Type','')
            if r.status_code==429:
                time.sleep(5+a*6); continue
            if r.status_code==200 and len(r.content)>20000 and ('image' in ct or r.content[:2]==b'\xff\xd8'):
                return r.content
        except Exception as e:
            if a==2: print('  DLERR',type(e).__name__,str(e)[:60])
        time.sleep(1.5+a*2)
    return None
def weserv(u):
    bare=u.split('?')[0].replace('https://','').replace('http://','')
    return 'https://images.weserv.nl/?url='+urllib.parse.quote(bare,safe='')+'&w=1600&output=jpg'
def slugify(t):
    s=re.sub(r'[^A-Za-z0-9]+','_',t.replace('File:','')).strip('_')[:38]
    return s or 'img'
def download_one(m,sid,idx,d):
    tries=[(m.get('thumbUrl'),'commons_thumb'),(m.get('originalUrl'),'commons_original')]
    if m.get('originalUrl'): tries.append((weserv(m['originalUrl']),'weserv_proxy'))
    for u,via in tries:
        if not u: continue
        b=fetch(u)
        if not b: continue
        try:
            im=Image.open(io.BytesIO(b)); im.load()
            if im.format!='JPEG' or im.width<400 or im.height<400: print('  DECODE_REJECT',via,im.format,im.size); continue
        except Exception as e:
            print('  DECODE_ERR',via,type(e).__name__); continue
        fn=f"{idx:02d}_{slugify(m['title'])}.jpg"; fp=d/fn; fp.write_bytes(b)
        out={**m,'id':sid,'idx':idx,'file':str(fp.relative_to(R)).replace('\\','/'),'downloadUrl':u,'via':via,
          'naturalWidth':im.width,'naturalHeight':im.height,'bytes':len(b),
          'sha256':hashlib.sha256(b).hexdigest(),'downloaded':datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
        (d/(fp.stem+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf-8')
        return out
    return None
def main():
    want=[x for x in sys.argv[1:] if not x.startswith('--')]
    force='--force' in sys.argv
    idxp=OUT/'index.json'; idx=json.loads(idxp.read_text('utf-8')) if idxp.exists() else {}
    prog={'updated':datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),'stations':{},'errors':{}}
    for sid,qs in QUERIES.items():
        if want and sid not in want: continue
        d=OUT/sid; d.mkdir(parents=True,exist_ok=True)
        if not force and len(idx.get(sid,[]))>=MAX_CAND and all((R/x['file']).exists() for x in idx[sid]):
            prog['stations'][sid]=len(idx[sid]); print(sid,'skip',len(idx[sid])); continue
        pool=[]; seen=set()
        for q in qs:
            for m in search(q):
                if m['title'] in seen or m['sourcePage'] in seen: continue
                seen.add(m['title']); seen.add(m['sourcePage']); pool.append(m)
            time.sleep(0.8)
            if len(pool)>=12: break
        got=[]
        for m in pool:
            if len(got)>=MAX_CAND: break
            x=download_one(m,sid,len(got)+1,d)
            if x: got.append(x); time.sleep(0.5)
        idx[sid]=got; idxp.write_text(json.dumps(idx,ensure_ascii=False,indent=1),'utf-8')
        prog['stations'][sid]=len(got)
        if not got: prog['errors'][sid]='no candidate downloaded'
        print(sid,len(pool),'pool ->',len(got),'cands',[(x['title'][:35],x['license'],x['via']) for x in got[:1]])
    (R/'research'/'photo-candidates-summary.json').write_text(json.dumps(prog,ensure_ascii=False,indent=1),'utf-8')
    print('DONE stations',len(prog['stations']),'total',sum(prog['stations'].values()),'empty',list(prog['errors']))
if __name__=='__main__': main()
