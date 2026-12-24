from pathlib import Path
from PIL import Image
import shutil
root=Path('E:/3D地图/hubei-guide')
im=Image.open(root/'photos/chongyang-government.jpg')
print('古隆中候选实像素',im.size)
if im.width<400 or im.height<400:raise SystemExit('尺寸不符')
shutil.copyfile(root/'photos/chongyang-government.jpg',root/'photos/final/chongyang.jpg')
