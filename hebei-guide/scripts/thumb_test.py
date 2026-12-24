import urllib.request,io,hashlib
from PIL import Image
urls=["https://upload.wikimedia.org/wikipedia/commons/thumb/6/6a/Jinshangling2.jpg/800px-Jinshangling2.jpg","https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6a/Jinshangling2.jpg/960px-Jinshangling2.jpg","https://commons.wikimedia.org/wiki/Special:Redirect/file/Jinshangling2.jpg?width=800"]
for u in urls:
 try:
  req=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0","Accept":"image/*"});b=urllib.request.urlopen(req,timeout=45).read();im=Image.open(io.BytesIO(b));print(u,im.size,hashlib.sha256(b).hexdigest(),flush=True)
 except Exception as e:print(u,repr(e),flush=True)
