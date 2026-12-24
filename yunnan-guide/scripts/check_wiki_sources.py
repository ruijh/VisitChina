# -*- coding: utf-8 -*-
import os, json, urllib.request, urllib.parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
titles=['云南石林','滇池','西山 (昆明)','大理古城','崇圣寺三塔','洱海','丽江古城','玉龙雪山','束河镇','虎跳峡','泸沽湖','噶丹·松赞林寺','梅里雪山','红河哈尼梯田','建水县','普者黑','腾冲热海','中国科学院西双版纳热带植物园','抚仙湖','元谋土林','建水古城','普者黑景区']
url='https://zh.wikipedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','titles':'|'.join(titles),'prop':'info','inprop':'url','redirects':1,'format':'json','formatversion':2})
req=urllib.request.Request(url,headers={'User-Agent':'YunnanGuideResearch/1.0 (local educational project)'})
with urllib.request.urlopen(req,timeout=30) as r: j=json.loads(r.read().decode('utf-8'))
out={'apiUrl':url,'retrievedAt':'2026-12-24','pages':[]}
for p in j.get('query',{}).get('pages',[]):
    out['pages'].append({'title':p.get('title'),'missing':p.get('missing',False),'url':p.get('fullurl'),'pageid':p.get('pageid')})
json.dump(out,open(os.path.join(ROOT,'research','wiki_sources_check.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
for p in out['pages']: print('MISSING' if p['missing'] else 'OK',p['title'],p['url'])
print('redirects',[(r['from'],r['to']) for r in j.get('query',{}).get('redirects',[])])
print('normalized',[(r['from'],r['to']) for r in j.get('query',{}).get('normalized',[])])
