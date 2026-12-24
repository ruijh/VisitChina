import urllib.request
from pathlib import Path
from PIL import Image
base=Path('E:/3D地图/hubei-guide/photos')
name=base/'sanyou-source-unicode.txt'
name.write_text('File:长江三峡最美的地方-三峡人家.jpg',encoding='utf-8')
url=base/'sanyou-clear-url.txt'
url.write_text('https://upload.wikimedia.org/wikipedia/commons/thumb/b/b4/%E9%95%BF%E6%B1%9F%E4%B8%89%E5%B3%A1%E6%9C%80%E7%BE%8E%E7%9A%84%E5%9C%B0%E6%96%B9-%E4%B8%89%E5%B3%A1%E4%BA%BA%E5%AE%B6.jpg/960px-%E9%95%BF%E6%B1%9F%E4%B8%89%E5%B3%A1%E6%9C%80%E7%BE%8E%E7%9A%84%E5%9C%B0%E6%96%B9-%E4%B8%89%E5%B3%A1%E4%BA%BA%E5%AE%B6.jpg',encoding='utf-8')
