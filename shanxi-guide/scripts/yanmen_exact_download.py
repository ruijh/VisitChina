from pathlib import Path
from research_sources import get
from PIL import Image
import hashlib,json
r=Path(__file__).resolve().parents[1]
url='https://commons.wikimedia.org/wiki/Special:Redirect/file/20250605_Tianxian_Men.jpg?width=1280'
b=get(url)
p=r/'photos/final/shanxi_09.jpg'
p.write_bytes(b)
with Image.open(p) as im:
    assert im.format=='JPEG'
    im.load()
    size=im.size
    im.thumbnail((1000,1000))
    im.convert('RGB').save(r/'photos/candidates/shanxi_09.jpg',quality=88)
print('exact Tianxian Men',len(b),hashlib.sha256(b).hexdigest(),size)
