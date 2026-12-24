import requests, json, time
S=requests.Session(); S.headers.update({'User-Agent':'Guangdong20StopOfflineMap/1.0 (category probe 2)'})
cands=['Lianzhou Underground River','Lianzhou','Lianzhou City','Qingyuan','Caves of Guangdong','Underground rivers','Tai\'an Lou','Taian Lou (Dabu)','Dabu County','Hakka architecture','Weilongwu','Meizhou','Dabu','Hakka walled villages','Huguangyan','Huguangyan Maar Lake','Zhanjiang','Huizhou West Lake','Huizhou West Lake Scenic Area']
for i in range(0,len(cands),15):
    chunk=cands[i:i+15]
    r=S.get('https://commons.wikimedia.org/w/api.php',params={'action':'query','format':'json','titles':'|'.join('Category:'+c for c in chunk),'prop':'categoryinfo'},timeout=30)
    j=r.json(); pages=j.get('query',{}).get('pages',{}); by={p['title']:p for p in pages.values()}
    for c in chunk:
        p=by.get('Category:'+c,{}); ok='missing' not in p
        print(('OK ' if ok else '-- ')+c, p.get('categoryinfo'),flush=True)
    time.sleep(1.2)
