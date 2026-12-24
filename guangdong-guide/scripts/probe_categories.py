import requests, json, time
S=requests.Session(); S.headers.update({'User-Agent':'Guangdong20StopOfflineMap/1.0 (category research)'})
cands=['Canton Tower','Chen Clan Ancestral Hall','Mount Danxia','Danxia Mountain','Danxia Shan','Nanhua Temple','Nanhua Temple (Shaoguan)','Kaiping Diaolou','Kaiping Diaolou and Villages','Zili Village','Seven Star Crags','Dinghu Mountain','Dinghushan','Huizhou West Lake','Mount Luofu','Luofu Mountain','Guangji Bridge','Guangji Bridge (Chaozhou)','Nan\'ao Island','Nan\'ao County','Zhuhai Fisher Girl','Dapeng Fortress','Foshan Ancestral Temple','Lianzhou Underground River','Meiguan Pass','Meiling Pass','Wanlv Lake','Xinfengjiang Reservoir','Tai\'an Lou','Taian Lou','Huguangyan','Huguangyan Lake','Former Residence of Sun Yat-sen','Former Residence of Sun Yat-sen (Zhongshan)']
res={}
for i in range(0,len(cands),15):
    chunk=cands[i:i+15]
    r=S.get('https://commons.wikimedia.org/w/api.php',params={'action':'query','format':'json','titles':'|'.join('Category:'+c for c in chunk),'prop':'categoryinfo'},timeout=30)
    j=r.json(); pages=j.get('query',{}).get('pages',{})
    bytitle={p['title']:p for p in pages.values()}
    for c in chunk:
        p=bytitle.get('Category:'+c,{})
        ok='missing' not in p
        res[c]={'exists':ok,'files':p.get('categoryinfo',{}).get('files'),'subcats':p.get('categoryinfo',{}).get('subcats')}
        print(('OK ' if ok else '-- ')+c,res[c],flush=True)
    time.sleep(1)
json.dump(res,open(r'E:\3D地图\guangdong-guide\research\commons-category-probe.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
