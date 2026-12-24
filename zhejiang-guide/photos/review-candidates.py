import io,requests,os
from PIL import Image
names=[["moganshan03","https://inews.gtimg.com/om_bt/OLYFPv4WWvTVv3vDC8rbujZjjiD5m7cg5V9GJAa0HSD9YAA/641"],["moganshan19","https://inews.gtimg.com/om_bt/OA1KefgB9Ipif31VynQsKTnlcuq-8hxeIrhXpiWuzuEQIAA/1000"],["moganshan20","https://inews.gtimg.com/om_bt/Out45k3j3XnmOSqXbmp-Pw5PUoWsu1DXKCPleiiABVp7EAA/1000"],["xixi-source","http://www.people.com.cn/mediafile/pic/BIG/20200401/7/7359258710266065239.jpg"]]
for id,u in names:
 try:
  r=requests.get(u,timeout=35)
  im=Image.open(io.BytesIO(r.content)).convert("RGB")
  print(id,r.status_code,im.size)
  im.save("E:/3D地图/zhejiang-guide/photos/review/"+id+".jpg",quality=90)
 except Exception as e:print(id,repr(e))
