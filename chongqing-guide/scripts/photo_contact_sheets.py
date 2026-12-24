import sys,json,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
R=Path(__file__).resolve().parents[1]
idx=json.loads((R/'photos/candidates/index.json').read_text('utf-8'))
OUT=R/'photos/review/sheets'; OUT.mkdir(parents=True,exist_ok=True)
try: font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',36)
except Exception: font=ImageFont.load_default()
CW,CH,HH=800,640,46
want=[x for x in sys.argv[1:] if not x.startswith('--')]
mp=OUT/'manifest.json'
manifest=json.loads(mp.read_text('utf-8')) if (want and mp.exists()) else {}
for sid,cands in idx.items():
  if want and sid not in want: continue
  cands=cands[:4]
  if not cands: print('SKIP',sid); continue
  sheet=Image.new('RGB',(CW*2,CH*2),(24,24,24)); dr=ImageDraw.Draw(sheet)
  tiles=[]
  for n,c in enumerate(cands):
    col,row=n%2,n//2; x0,y0=col*CW,row*CH
    dr.rectangle([x0,y0,x0+CW-2,y0+HH-2],fill=(20,60,90))
    dr.text((x0+14,y0+4),f'{n+1}  {sid}',font=font,fill=(255,255,255))
    fp=R/c['file']
    try:
      im=Image.open(fp); im=ImageOps.exif_transpose(im).convert('RGB')
      im=ImageOps.contain(im,(CW-8,CH-HH-8))
      px=x0+(CW-im.width)//2; py=y0+HH+(CH-HH-im.height)//2
      sheet.paste(im,(px,py))
    except Exception as e:
      dr.text((x0+20,y0+80),'LOAD ERROR '+type(e).__name__,font=font,fill=(255,80,80))
    tiles.append({'pos':n+1,'idx':c['idx'],'file':c['file'],'title':c['title'],'license':c.get('license'),'artist':c.get('artist')})
  out=OUT/(sid+'.jpg'); sheet.save(out,'JPEG',quality=88)
  manifest[sid]={'sheet':str(out.relative_to(R)).replace('\\','/'),'tiles':tiles}
  print(sid,len(tiles),out.name)
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=1),'utf-8')
print('DONE sheets',len(manifest))
