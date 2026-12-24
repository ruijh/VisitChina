# -*- coding: utf-8 -*-
import json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]; C=ROOT/'data/photos/candidates'; R=ROOT/'research'
log=json.load(open(C/'download-log.json',encoding='utf-8')); pool=json.load(open(C/'candidate-pool.json',encoding='utf-8')); names={x['id']:x['name'] for x in pool}
by={}
for x in log:
    if x['result']['ok']: by.setdefault(x['id'],[]).append(x)
try: font=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',15); small=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',12)
except: font=ImageFont.load_default(); small=font
blocks=[]
for sid,items in by.items():
    for k in range(0,len(items),4):
        blocks.append((sid,names.get(sid,sid),items[k:k+4]))
per=4; sheets=[]
for s in range(0,len(blocks),per):
    sheet=Image.new('RGB',(1280,900),(20,24,30)); dr=ImageDraw.Draw(sheet)
    for bi,(sid,nm,items) in enumerate(blocks[s:s+per]):
        ox=(bi%2)*640; oy=(bi//2)*450
        dr.rectangle([ox+2,oy+2,ox+637,oy+447],outline=(70,90,110),width=1)
        dr.text((ox+8,oy+5),f'{sid} / {nm}  ({len(items)})',font=font,fill=(255,220,120))
        for ci,x in enumerate(items):
            cx=ox+8+(ci%2)*318; cy=oy+28+(ci//2)*208
            im=Image.open(ROOT/x['file']).convert('RGB'); im.thumbnail((310,170))
            sheet.paste(im,(cx+(310-im.width)//2,cy+(170-im.height)//2))
            w,h=x['result']['size']; dr.text((cx+2,cy+172),f"idx {x['idx']}  {w}x{h}  {x['license'][:20]}",font=small,fill=(210,230,245))
    p=R/f'contact-{s//per+1:02d}.jpg'; sheet.save(p,quality=88); sheets.append(p.name)
print('blocks',len(blocks),'sheets',sheets)
