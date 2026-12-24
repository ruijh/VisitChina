import requests,io
from PIL import Image
u="https://thumb.wikimedia.org/wikipedia/commons/thumb/9/98/%E5%A4%A9%E4%B8%80%E9%98%8120211031_01.jpg/1280px-%E5%A4%A9%E4%B8%80%E9%98%8120211031_01.jpg"
r=requests.get(u,timeout=40,headers={"User-Agent":"ZhejiangGuide-PhotoResearch/1.0","Referer":"https://commons.wikimedia.org/"})
im=Image.open(io.BytesIO(r.content)).convert("RGB");print(im.size)
im.save("E:/3D地图/zhejiang-guide/photos/final/jiangnan.jpg",quality=90)
