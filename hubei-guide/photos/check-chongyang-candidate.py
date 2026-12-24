from PIL import Image,ImageOps
from pathlib import Path
root=Path('E:/3D地图/hubei-guide/photos')
files=['chongyang-same-page.jpg','enshi-original.jpg','mingxianling-original.jpg']
canv=Image.new('RGB',(540,1280),(22,28,35))
for i,name in enumerate(files):
    im=ImageOps.exif_transpose(Image.open(root/name)).convert('RGB')
    print(name,im.size)
    im.thumbnail((480,375))
    canv.paste(im,(20,20+i*420))
canv.save(root/'review-chongyang.jpg',quality=92)
