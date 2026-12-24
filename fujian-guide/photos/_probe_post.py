import urllib.request, urllib.parse, json, time
HD={'User-Agent':'FujianTravelMapBot/1.0 (independent offline educational 3D map) python-urllib'}
titles=['File:Wuyi Mountains Sea of clouds 4.jpg','File:190801 天游峰景区 （1）.jpg','File:Wuyi Shan Fengjing Mingsheng Qu 2012.08.24 07-03-03.jpg','File:Wuyishan, Fujian, China.jpg']*3
data=urllib.parse.urlencode({'action':'query','titles':'|'.join(titles),'prop':'imageinfo','iiprop':'url|extmetadata|size|mime','iiurlwidth':'1400','format':'json'}).encode()
t=time.time()
try:
  r=urllib.request.urlopen(urllib.request.Request('https://commons.wikimedia.org/w/api.php',data=data,headers=HD),timeout=45); b=r.read(); print('POST',r.status,len(b),round(time.time()-t,1)); d=json.loads(b); print('pages',len(d.get('query',{}).get('pages',{})), 'err', d.get('error'))
except Exception as e:
  print('ERR',repr(e)); 
  try: print(e.read()[:300])
  except: pass