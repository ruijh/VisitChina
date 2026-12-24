import requests,io
from PIL import Image
u="https://news.qq.com/rain/a/20230714A039BA00"
j=requests.get(u,timeout=40).text
for text in ["小野","剑池","禅师","石刻"]:print(text,j.find(text))
i=j.find("originAttribute")
print(i)
print(j[i:i+26000])
