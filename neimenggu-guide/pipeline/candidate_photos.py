"""Download candidate source pages and compositional fallback images for visual selection.
Selected image is not checked automatically: coordinates/visit target are reviewed independently.
"""
import json,html,io,time,urllib.parse,re,concurrent.futures
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from http_utils import ROOT,request,sha256_bytes
P={ 'neimenggu_01':['陈巴尔虎 莫尔格勒河 02.jpg','陈巴尔虎 莫尔格勒之第三观景台区 04.jpg','陈巴尔虎旗 莫尔格勒河景区 01.jpg','莫尔格勒河景区 游客中心入口 20250713.jpg'],
'neimenggu_02':['ChineseBorderGate1.JPG','Gates on the border - panoramio.jpg','China Mongolia Russia border - panoramio.jpg'],
'neimenggu_05':['成吉思汗陵2021.jpg','1995 Mausoleum of Genghis Khan, Inner Mongolia.jpg','GhinggisKhanMausoleum.jpg','GhinggisKhanMausoleumGate.jpg'],
'neimenggu_06':['内蒙古-响沙湾景区 - panoramio.jpg','Kubuqi desert.tout terrain.jpg','Kubuqi.chameaux.jpg','沙漠船 - panoramio.jpg'],
'neimenggu_07':['Xilamuren Temple 普会寺, Damao, Inner Mongolia, 2020 (52423861540).jpg'],
'neimenggu_15':['鸟瞰五当召.JPG','五当召 - panoramio.jpg','InnerMongoliaBuddhistTemple.jpg','五当召前殿.jpg'],
'neimenggu_17':['Hongshan, Chifeng, Inner Mongolia, China - panoramio.jpg','Hongshan, Chifeng, Inner Mongolia, China - panoramio (1).jpg','Hongshan, Chifeng, Inner Mongolia, China - panoramio (4).jpg','Hongshan, Chifeng, Inner Mongolia, China - panoramio (5).jpg'],
'neimenggu_18':['草原风景.jpg','1965-01 锡林郭勒盟草原.jpg'],
'neimenggu_20':['内蒙古 居延海湿地公园 - panoramio.jpg','内蒙古 额济纳 居延海湿地 - panoramio.jpg','内蒙古 额济纳 居延海芦苇 - panoramio.jpg','内蒙古 额济纳 居延海夕阳 - panoramio.jpg'] }
def work(entry):
    ident,file=entry
    url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','titles':'File:'+file,'prop':'imageinfo|coordinates','iiprop':'url|extmetadata|size|mime','iiurlwidth':1600})
    try:
        raw,_,_,_=request(url,timeout=100,attempts=2)
        j=json.loads(raw); p=list(j['query']['pages'].values())[0]
        ii=p['imageinfo'][0]
        downloadurl=ii.get('thumburl') or ii['url']
        b,headers,status,final=request(downloadurl,timeout=100,attempts=3)
        im=Image.open(io.BytesIO(b)); im.load()
        ext='.'+im.format.lower().replace('jpeg','jpg')
        path=ROOT/'photos/candidates'/ident/(str(P[ident].index(file)+1)+ext)
        path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(b)
        metadata={k:v.get('value') for k,v in ii.get('extmetadata',{}).items()}
        (path.parent/(path.stem+'.json')).write_text(json.dumps({'id':ident,'file':file,'title':p.get('title'),'page':ii.get('descriptionurl'),'original_url':ii.get('url'),'downloadedUrl':downloadurl,'bytes':len(b),'sha256':sha256_bytes(b),'decodedSize':list(im.size),'format':im.format,'artist':metadata.get('Artist'),'license':metadata.get('LicenseShortName'),'licenseUrl':metadata.get('LicenseUrl'),'metadata':metadata,'coordinates':p.get('coordinates')},ensure_ascii=False,indent=2),encoding='utf-8')
        print(ident,file,im.size,flush=True)
        return path
    except Exception as e:
        print('FAIL',ident,file,repr(e),flush=True);return None

with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:paths=list(pool.map(work,[(i,f) for i,files in P.items() for f in files]))
for ident,files in P.items():
    records=[p for p in paths if p and p.parent.name==ident]
    if not records:continue
    tiles=[]
    (ROOT/"research/contact-sheets").mkdir(parents=True,exist_ok=True)
    for p in records:
        im=Image.open(p); im.thumbnail((400,250)); tiles.append((im.copy(),p.stem))
    w=840; h=((len(tiles)+1)//2)*300
    canvas=Image.new('RGB',(w,h),(230,234,222));draw=ImageDraw.Draw(canvas)
    for k,(im,idx) in enumerate(tiles):
        x=(k%2)*420+10; y=(k//2)*300+10
        canvas.paste(im,(x+(400-im.width)//2,y));draw.text((x,y+255),idx+' | '+ident,fill=(0,0,0))
    canvas.save(ROOT/'research/contact-sheets'/f'{ident}.jpg',quality=90)
