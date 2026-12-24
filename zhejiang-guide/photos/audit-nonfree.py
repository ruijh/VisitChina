import requests,re
for ident,url in [("tonglu","http://vip.people.com.cn/albumsDetail?aid=1819513&pid=13341852"),("shenxianju","http://vip.people.com.cn/albumsDetail?aid=1375417&pid=9617944")]:
 text=requests.get(url,timeout=30).text
 print("STATION",ident)
 for word in ("摄影","作者","版权","使用","购买"):
  for m in list(re.finditer(word,text))[:8]:print(re.sub("<[^>]+>","",text[max(0,m.start()-120):m.start()+300]))
