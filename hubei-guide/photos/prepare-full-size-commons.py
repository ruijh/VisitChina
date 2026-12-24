from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
import json, shutil
root = Path('E:/3D地图/hubei-guide')
canvas = Image.new('RGB', (1000, 470), (20, 25, 32))
draw = ImageDraw.Draw(canvas)
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
except OSError:
    font = ImageFont.load_default()
records=[]
for i,(id,name) in enumerate([('enshi_canyon','enshi-original.jpg'),('mingxianling','mingxianling-original.jpg')]):
    src=root/'photos'/name
    im=ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    print(id,im.size,src.stat().st_size)
    if im.width<400:raise SystemExit('照片宽不足400:'+id)
    shutil.copyfile(src,root/'photos/final'/f'{id}.jpg')
    canvas.paste(ImageOps.fit(im,(480,330)),(i*500+10,10))
    draw.text((i*500+10,358),id,fill='white',font=font)
    draw.text((i*500+10,399),str(im.size),fill='white',font=font)
    records.append({'id':id,'file':name,'originalSize':im.size,'page':'沿用Commons原选片记录'})
canvas.save(root/'photos/full-size-commons-review.jpg',quality=94)
(root/'photos/full-size-commons-evidence.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
