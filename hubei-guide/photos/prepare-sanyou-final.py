from pathlib import Path
from PIL import Image
root=Path('E:/3D地图/hubei-guide')
src=root/'photos/sanyou-clear.jpg'
im=Image.open(src)
im.verify()
im=Image.open(src).convert('RGB')
print('候选真实像素',im.size)
if im.width<400:raise SystemExit('候选宽度不达400')
im.save(root/'photos/final/sanyou.jpg',quality=95)
print('替换图',root/'photos/final/sanyou.jpg',im.size,(root/'photos/final/sanyou.jpg').stat().st_size)
