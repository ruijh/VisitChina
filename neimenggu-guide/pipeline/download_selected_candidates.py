import json,io,html,hashlib,re,time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from PIL import Image,ImageDraw
from http_utils import ROOT,request,sha256_bytes
src=json.loads((ROOT/'research/raw/selected-candidates-metadata.json').read_text(encoding='utf-8'))
pages=dict(src['pages'])
for value in src['queryResults'].values():
    ps=value.get('query',{}).get('pages',[])
    if isinstance(ps,dict):ps=list(ps.values())
    for p in ps:pages.setdefault(p.get('title'),p)
# Add exact candidates known from separate earlier API searches.
for query,body in json.loads((ROOT/'research/raw/commons-literature-search.json').read_text(encoding='utf-8')).items():
    for p in body.get('pages',[]):pages.setdefault(p.get('title'),p)
def text(value):return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',str(value or '')))).strip()
def progress_file():
    p=ROOT/'research/photos-download-state.json'
    old=json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}
    return p,old
pfile,state=progress_file()
for group,files in src['queryGroups'].items():
    for name in files:
        p=pages.get('File:'+name)
        if not p or p.get('missing') is not None or not p.get('imageinfo'):
            print('MISSING',group,name,flush=True);continue
        ii=p['imageinfo'][0] if isinstance(p.get('imageinfo'),list) else p.get('imageinfo',{});md=ii.get('extmetadata',{})
        url=ii.get('thumburl',ii.get('url'))
        def key(key,default=None):v=md.get(key,{});return v.get('value',default) if isinstance(v,dict) else v
        rec={'id':group,'file':name,'title':p['title'],'page':ii['descriptionurl'],'original_url':ii['url'],'artist':text(key('Artist')),'license':key('LicenseShortName') or '授权未确认','licenseUrl':key('LicenseUrl'),'position_evidence':'Commons file coordinates / OSM listed separately; photography coordinate not necessarily visit point','cameraCoordsWgs84':p.get('coordinates'),'decoded_size_meta':[ii.get('width'),ii.get('height')],'notes':text(key('ImageDescription')),'checked':False,'visual_status':'await_batch_visual_analysis'}
        fileshort=html.escape(name.replace('/','_'))
        stem=hashlib.sha1(name.encode()).hexdigest()[:10]
        pdir=ROOT/'photos/raw_candidates'/group;pdir.mkdir(parents=True,exist_ok=True)
        imagepath=next((pdir/(stem+ext) for ext in ['.jpg','.png','.jpeg']),None)
        try:
            if imagepath.exists(): b=imagepath.read_bytes()
            else:
                b,_,status,_=request(url,timeout=90,attempts=3)
                imagepath.write_bytes(b)
            im=Image.open(io.BytesIO(b));im.load()
            rec.update(file=str(imagepath.relative_to(ROOT)).replace('\\','/'),sha256=sha256_bytes(b),decoded_size=list(im.size),bytes=len(b),format=im.format,decode_validated=True)
            with Image.open(imagepath) as display:
                display.thumbnail((360,240))
                tile=Image.new('RGB',(360,250),(230,233,220));tile.paste(display,((360-display.width)//2,0))
                w=ROOT/'research/contact-sheets'/group;w.mkdir(parents=True,exist_ok=True);tile.save(w/(stem+'.jpg'),quality=90)
        except Exception as e:rec['error']=repr(e)
        state.setdefault(group,[]).append(rec)
        print('PHOTO_DONE',group,name,rec.get('decoded_size'),rec.get('error',''),rec['license'],flush=True)
        time.sleep(.8)
        pfile.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
print('done',pfile)
