import json, os, time, urllib.request, urllib.parse, datetime
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
titles={
 'terracotta-army':'Terracotta Army','giant-wild-goose-pagoda':'Giant Wild Goose Pagoda','small-wild-goose-pagoda':'Small Wild Goose Pagoda','xian-city-wall':"Fortifications of Xi'an",'huaqing-palace':'Huaqing Pool','shaanxi-history-museum':'Shaanxi History Museum','daming-palace':'Daming Palace','weiyang-palace':'Weiyang Palace','mount-hua':'Mount Hua','mount-taibai':'Mount Taibai','famen-temple':'Famen Temple','qianling':'Qianling Mausoleum','maoling':'Maoling','yellow-emperor-mausoleum':'Mausoleum of the Yellow Emperor','hukou-waterfall':'Hukou Waterfall','baota-mountain':'Pagoda Hill','yangjialing':'Yangjialing','qingmuchuan':'Qingmuchuan','zhenbeitai':'Zhenbeitai','jinsi-gorge':'Jinsi Gorge'}
path=os.path.join(BASE,'research','raw','coords-recheck.json')
out=json.load(open(path,encoding='utf-8')) if os.path.exists(path) else {}
for sid,title in titles.items():
 q=urllib.parse.urlencode({'action':'query','prop':'coordinates|info','titles':title,'redirects':'1','format':'json','colimit':'max','inprop':'url'})
 url='https://en.wikipedia.org/w/api.php?'+q
 rec={'title':title,'url':url,'retrievedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'ShaanxiGuideResearch/1.0 (coordinate verification; local educational map)','Accept':'application/json'})
  with urllib.request.urlopen(req,timeout=18) as r:
   rec['httpStatus']=r.status
   data=json.loads(r.read())
  pages=data.get('query',{}).get('pages',{})
  p=next(iter(pages.values()),{})
  rec.update({'resolved':p.get('title'),'fullurl':p.get('fullurl'),'missing':'missing' in p,'coords':p.get('coords',[])})
 except Exception as e: rec['error']=str(e)
 out[sid]=rec
 json.dump(out,open(path,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
 print(sid,rec.get('httpStatus'),rec.get('fullurl'),rec.get('coords'),rec.get('error',''),flush=True)
 time.sleep(1.0)
