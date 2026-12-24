import requests,io
from PIL import Image
u="http://subsites.chinadaily.com.cn/ezhejiang/hangzhou/att/20180614/1528943758415020361.jpg"
r=requests.get(u,timeout=40)
print(r.status_code,len(r.content))
im=Image.open(io.BytesIO(r.content)).convert("RGB")
print(im.size)
assert im.width>=400 and im.height>=400
im.save("E:/3D地图/zhejiang-guide/photos/final/xixi.jpg",quality=90)
