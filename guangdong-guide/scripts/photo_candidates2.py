# -*- coding: utf-8 -*-
import requests, json, time, html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'data/photos/candidates'
S=requests.Session(); S.headers.update({'User-Agent':'Guangdong20StopOfflineMap/1.0 (photo candidate research; independent project)'})
search=json.loads((OUT/'search-results.json').read_text(encoding='utf-8')); byid={x['id']:x for x in search}
def val(ex,k): return html.unescape(html.unescape(str(ex.get(k,{}).get('value','')))).replace('<span class="aution"></span>','').strip()
def api(host,params,tries=5):
    last=None
    for att in range(tries):
        try:
            r=S.get('https://'+host+'/w/api.php',params=params,timeout=35)
            if r.status_code==200 and r.text.lstrip().startswith('{'):
                j=r.json()
                if 'error' in j and j['error'].get('code')=='maxlag': time.sleep(4*(att+1)); continue
                return j
            last='http %s'%r.status_code; time.sleep(4*(att+1))
        except Exception as e: last=repr(e); time.sleep(4*(att+1))
    raise RuntimeError(last)
def parse_pages(j,source):
    rows=[]
    for p in j.get('query',{}).get('pages',{}).values():
        ii=(p.get('imageinfo') or [{}])[0]; ex=ii.get('extmetadata',{})
        if not ii: continue
        rows.append({'title':p.get('title'),'source':source,'mime':ii.get('mime'),'width':ii.get('width'),'height':ii.get('height'),'size':ii.get('size'),'thumburl':ii.get('thumburl'),'thumbwidth':ii.get('thumbwidth'),'thumbheight':ii.get('thumbheight'),'url':ii.get('url'),'pageUrl':ii.get('descriptionurl'),'description':val(ex,'ImageDescription'),'artistRaw':ex.get('Artist',{}).get('value',''),'artist':val(ex,'Artist'),'credit':val(ex,'Credit'),'license':val(ex,'LicenseShortName'),'licenseUrl':ex.get('LicenseUrl',{}).get('value',''),'usageTerms':val(ex,'UsageTerms'),'dateTimeOriginal':val(ex,'DateTimeOriginal'),'gps':(val(ex,'GPSLatitude')+' '+val(ex,'GPSLongitude')).strip()})
    return rows
def category(cat, limit=24):
    j=api('commons.wikimedia.org',{'action':'query','format':'json','generator':'categorymembers','gcmtitle':'Category:'+cat,'gcmtype':'file','gcmlimit':limit,'prop':'imageinfo','iiprop':'url|extmetadata|size|mime','iiurlwidth':960,'iiextmetadatafilter':'ImageDescription|Artist|Credit|LicenseShortName|LicenseUrl|UsageTerms|DateTimeOriginal|GPSLatitude|GPSLongitude'})
    rows=parse_pages(j,'Commons category:'+cat)
    rows=[r for r in rows if r['mime']=='image/jpeg' and (r['width'] or 0)>=1000]
    # prefer landscape, exclude maps/diagrams/logos/sketches by title
    bad=['map','sketch','plan','diagram','logo','chart','seal','locator','svg','drawing']
    rows.sort(key=lambda r: (any(b in (r['title'] or '').lower() for b in bad), -min(r['width'],r['height']), r['title']))
    return rows
def commons_info(titles):
    out=[]
    for i in range(0,len(titles),25):
        j=api('commons.wikimedia.org',{'action':'query','format':'json','titles':'|'.join(titles[i:i+25]),'prop':'imageinfo','iiprop':'url|extmetadata|size|mime','iiurlwidth':960,'iiextmetadatafilter':'ImageDescription|Artist|Credit|LicenseShortName|LicenseUrl|UsageTerms|DateTimeOriginal|GPSLatitude|GPSLongitude'})
        out+=parse_pages(j,'Commons file metadata via Wikipedia page images')
    return out
cats={'gztower':['Canton Tower'],'danxiashan':['Mount Danxia'],'nanhuasi':['Nanhua Temple'],'kaiping':['Zili Village','Kaiping Diaolou'],'qixingyan':['Seven Star Crags'],'dinghushan':['Dinghu Mountain'],'luofushan':['Mount Luofu'],'guangjiqiao':['Guangji Bridge (Chaozhou)'],'nanaodao':['Nan\'ao County'],'foshanzumiao':['Foshan Ancestral Temple'],'wanlvhu':['Xinfengjiang Reservoir']}
out=[]
for sid,name,q in [(x['id'],x['name'],x['query']) for x in search]:
    existing=byid[sid]
    rows=[r for r in existing.get('candidates',[]) if r.get('mime')=='image/jpeg' and (r.get('width') or 0)>=800]
    if sid in cats:
        got=[]
        for c in cats[sid]:
            try:
                cr=category(c)
                for r in cr: r['source']='Commons category:'+c
                got+=cr
            except Exception as e: print('CATFAIL',sid,c,repr(e),flush=True)
            time.sleep(1.2)
        # merge unique titles, category first
        seen=set(); merged=[]
        for r in got+rows:
            if r['title'] in seen: continue
            seen.add(r['title']); merged.append(r)
        rows=merged
        print(sid,'category rows',len(rows),flush=True)
        for r in rows[:6]: print('   ',r['title'],'|',r['width'],'x',r['height'],'|',r['license'],'|',r['artist'][:40],flush=True)
    elif len(rows)==0:
        # Wikipedia page images / images list for pages lacking a Commons category.
        wiki_pages={'zhuhaiyvnv':[('en','Zhuhai Fisher Girl'),('zh','珠海渔女')], 'lianzhoudixiahe':[('zh','连州地下河'),('en','Lianzhou Underground River')], 'meiguangudao':[('zh','梅關古道'),('en','Meiguan Pass')], 'taianlou':[('zh','泰安楼'),('en','Tai\'an Lou')], 'huguangyan':[('zh','湖光岩'),('en','Huguangyan')]}
        titles=[]
        for lang,page in wiki_pages.get(sid,[]):
            try:
                j=api('%s.wikipedia.org'%lang,{'action':'query','format':'json','titles':page,'redirects':1,'prop':'pageimages|images','piprop':'original|name','imlimit':'30'},tries=3)
                for p in j.get('query',{}).get('pages',{}).values():
                    if p.get('original') and p.get('pageimage'): pass
                    for im in p.get('images',[]):
                        t=im.get('title','')
                        if t.startswith('File:') and t.lower().endswith(('.jpg','.jpeg')) and t not in titles: titles.append(t)
                time.sleep(2.0)
            except Exception as e: print('WIKIFAIL',sid,lang,repr(e),flush=True)
        try: rows=commons_info(titles) if titles else []
        except Exception as e: print('INFOFAIL',sid,repr(e),flush=True); rows=[]
        rows=[r for r in rows if r['mime']=='image/jpeg' and (r['width'] or 0)>=800]
        print(sid,'wiki image rows',len(rows),'from titles',len(titles),flush=True)
        for r in rows[:8]: print('   ',r['title'],'|',r['width'],'x',r['height'],'|',r['license'],'|',r['artist'][:40],flush=True)
    for i,r in enumerate(rows): r['rank']=i+1
    out.append({'id':sid,'name':name,'query':q,'candidates':rows})
    (OUT/'all-candidates.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    time.sleep(1.2)
print('DONE',[(x['id'],len(x['candidates'])) for x in out],flush=True)
