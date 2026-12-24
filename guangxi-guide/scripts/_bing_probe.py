# -*- coding: utf-8 -*-
import requests,re,html,sys,json
q=sys.argv[1]
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36","Accept-Language":"zh-CN,zh;q=0.9"}
r=requests.get("https://www.bing.com/images/search",params={"q":q,"form":"HDRSC2","first":1},headers=H,timeout=25)
c=r.text; print("HTTP",r.status_code,"len",len(c))
m=re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;',c); p=re.findall(r'purl&quot;:&quot;(https?://[^&]+?)&quot;',c); t=re.findall(r't&quot;:&quot;(.*?)&quot;',c)
print("murl",len(m),"purl",len(p),"t",len(t))
for i in range(min(5,len(m))): print(i,html.unescape(m[i])[:120],"|",html.unescape(p[i])[:100] if i<len(p) else "","|",html.unescape(t[i])[:50] if i<len(t) else "")
