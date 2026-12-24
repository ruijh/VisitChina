# -*- coding: utf-8 -*-
"""Use Commons broad title/text search; returns candidates only, never checked images."""
from research_sources import *
Q={
'shanxi_01':'Rishengchang','shanxi_02':'Yungang Cave 20','shanxi_03':'Xiantong Temple','shanxi_04':'Yingxian Pagoda','shanxi_05':'Xuankong Temple','shanxi_06':'Jinci Shanxi','shanxi_07':'Qiao Family Compound','shanxi_08':'Wang Family Compound','shanxi_09':'Yanmenguan','shanxi_10':'Hukou Waterfall','shanxi_11':'Dahuaishu','shanxi_12':'Guandi Temple Yuncheng','shanxi_13':'Yongle Palace','shanxi_14':'Pujiu Temple','shanxi_15':'Huangcheng Xiangfu','shanxi_16':'Baquanxia','shanxi_17':'Mianshan','shanxi_18':'Hengshan Shanxi','shanxi_19':'Foguang Temple','shanxi_20':'Nanchan Temple'}
rows=[]
for sid,q in Q.items():
    try:
        d=api('https://commons.wikimedia.org/w/api.php',{'action':'query','generator':'search','gsrsearch':q,'gsrnamespace':6,'gsrlimit':14,'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','format':'json','formatversion':2})
        items=[]
        for p in d.get('query',{}).get('pages',[]):
            i=(p.get('imageinfo')or[{}])[0];m=i.get('extmetadata')or{}
            if i.get('mime')!='image/jpeg'or i.get('width',0)<500:continue
            items.append({'title':p.get('title'),'page':i.get('descriptionurl'),'file_url':i.get('url'),'width':i.get('width'),'height':i.get('height'),'description':strip((m.get('ImageDescription')or{}).get('value')),'artist':strip((m.get('Artist')or{}).get('value')),'license':strip((m.get('LicenseShortName')or{}).get('value')),'license_url':strip((m.get('LicenseUrl')or{}).get('value')),'gps':[m.get('GPSLongitude',{}).get('value'),m.get('GPSLatitude',{}).get('value')],'date':(m.get('DateTimeOriginal')or{}).get('value')})
        rows.append({'id':sid,'query':q,'candidates':items})
        print('\n',sid,q,len(items),flush=True)
        for j,p in enumerate(items[:8]):print(j,p['title'],'|',p['description'][:80],'|',p['license'],flush=True)
    except Exception as e:rows.append({'id':sid,'query':q,'error':repr(e),'candidates':[]});print(sid,repr(e),flush=True)
    (OUT/'photo_candidates.json').write_text(json.dumps({'checked':False,'note':'broad results require per-image vision and metadata review','items':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    time.sleep(1.5)
