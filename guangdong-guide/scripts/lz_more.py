import json, urllib.request, io, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(r'E:\3D地图\guangdong-guide'); D=ROOT/'data/photos/candidates/lianzhoudixiahe'
urls=[('a','/static/upload/image/20261216/1797408896429141.jpg'),('b','/static/upload/image/20261216/1797408971234895.jpg'),('c','/static/upload/image/20261216/1797408508110799.jpg'),('d','/static/upload/image/20260304/1772592705603482.jpg'),('e','/static/upload/image/20260304/1772594397838017.jpg'),('f','/static/upload/image/20250827/1756282945810852.jpg'),('g','/static/upload/image/20250827/1756282996766049.jpg'),('h','/static/upload/image/20251015/1760514520872599.jpg')]
ok=[]
for tag,u in urls:
    try:
        req=urllib.request.Request('http://lzdxh.com'+u,headers={'User-Agent':'Mozilla/5.0 (GuangdongOfflineMapResearch/1.0)'})
        b=urllib.request.urlopen(req,timeout=30).read(); im=Image.open(io.BytesIO(b)); im.load()
        if im.format!='JPEG': print(tag,'not jpeg',im.format); continue
        p=D/('official_'+tag+'.jpg'); p.write_bytes(b); ok.append((tag,p,im.size,len(b))); print(tag,im.size,len(b),u)
    except Exception as e: print('ERR',tag,repr(e))
    time.sleep(0.3)
font=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',16)
cols=4; rows=(len(ok)+cols-1)//cols; sheet=Image.new('RGB',(1280,rows*260+10),(20,24,30)); dr=ImageDraw.Draw(sheet)
for i,(tag,p,size,nb) in enumerate(ok):
    ox=(i%cols)*320; oy=(i//cols)*260; im=Image.open(p).convert('RGB'); im.thumbnail((310,215)); sheet.paste(im,(ox+(310-im.width)//2,oy+5+(215-im.height)//2)); dr.text((ox+8,oy+225),f'official_{tag}  {size[0]}x{size[1]}',font=font,fill=(255,230,140))
sheet.save(ROOT/'research/contact-lianzhou-official.jpg',quality=88)
print('ok',len(ok))
