import json,html,re
def val(ex,k): return html.unescape(html.unescape(str(ex.get(k,{}).get('value','')))).replace('<span class="aution"></span>','').strip()
def clean(s): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',html.unescape(html.unescape(s or '')))).strip()
j=json.load(open(r'E:\3D地图\guangdong-guide\data\photos\candidates\zili-full.json',encoding='utf-8'))
rows=[]
for p in j.get('query',{}).get('pages',{}).values():
    ii=(p.get('imageinfo') or [{}])[0]; ex=ii.get('extmetadata',{})
    rows.append({'title':p['title'],'w':ii.get('width'),'h':ii.get('height'),'mime':ii.get('mime'),'lic':val(ex,'LicenseShortName'),'artist':clean(val(ex,'Artist')),'thumb':ii.get('thumburl'),'page':ii.get('descriptionurl'),'licUrl':ex.get('LicenseUrl',{}).get('value',''),'desc':clean(val(ex,'ImageDescription'))[:100]})
rows=[r for r in rows if r['mime']=='image/jpeg']
rows.sort(key=lambda r:(r['w']<r['h'], -(r['w'] or 0)))
print('ZILI total jpeg',len(rows))
for i,r in enumerate(rows[:22]): print(i,r['title'],r['w'],r['h'],r['lic'],r['artist'][:25],'|',r['desc'][:50])
print('\n--- LUOFU landscape in all-candidates')
ac=json.load(open(r'E:\3D地图\guangdong-guide\data\photos\candidates\all-candidates.json',encoding='utf-8'))
lu=[x for x in ac if x['id']=='luofushan'][0]['candidates']
for i,r in enumerate(lu):
    if (r.get('width') or 0)>=(r.get('height') or 0): print(i,r['title'],r['width'],r['height'],r.get('license'),clean(r.get('artist'))[:20])
print('\n--- DINGHU all titles')
dh=[x for x in ac if x['id']=='dinghushan'][0]['candidates']
for i,r in enumerate(dh): print(i,r['title'],r['width'],r['height'],r.get('license'))
