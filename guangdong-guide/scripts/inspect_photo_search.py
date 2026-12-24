import json,requests,time
p=r'E:\3D地图\guangdong-guide\data\photos\candidates\search-results.json'
j=json.load(open(p,encoding='utf-8'))
for x in j:
    if len(x.get('candidates',[]))==0:
        print('ZERO',x['id'],x.get('query'),x.get('meta'),x.get('error'))
print('--- retry tests')
S=requests.Session(); S.headers.update({'User-Agent':'Guangdong20StopOfflineMap/1.0 (photo research)'})
for q in ['Canton Tower','Danxia','Nanhua Temple','Kaiping Diaolou','Guangji Bridge','Nanao Island','Zhuhai Fisher Girl','Lianzhou Underground River','Meiguan Pass','Taian Lou','Huguangyan']:
    try:
        r=S.get('https://commons.wikimedia.org/w/api.php',params={'action':'query','format':'json','generator':'search','gsrsearch':q,'gsrnamespace':6,'gsrlimit':6,'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':960},timeout=40)
        print(q,r.status_code,len(r.content),r.text[:60].replace('\n',' '))
        if r.text.lstrip().startswith('{'):
            jj=r.json(); pages=jj.get('query',{}).get('pages',{}); print('   ',jj.get('error'),len(pages),[ (p.get('title'),p.get('imageinfo',[{}])[0].get('mime')) for p in list(pages.values())[:5]])
    except Exception as e: print('ERR',q,repr(e))
    time.sleep(2.2)
