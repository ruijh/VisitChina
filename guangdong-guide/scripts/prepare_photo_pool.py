# -*- coding: utf-8 -*-
import json, html, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; C=ROOT/'data/photos/candidates'
def val(ex,k): return html.unescape(html.unescape(str(ex.get(k,{}).get('value','')))).replace('<span class="aution"></span>','').strip()
def clean(s): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',html.unescape(html.unescape(s or '')))).strip()
def row_from_page(p,source=''):
    ii=(p.get('imageinfo') or [{}])[0]; ex=ii.get('extmetadata',{})
    return {'title':p.get('title'),'source':source,'mime':ii.get('mime'),'width':ii.get('width'),'height':ii.get('height'),'size':ii.get('size'),'thumburl':ii.get('thumburl'),'thumbwidth':ii.get('thumbwidth'),'thumbheight':ii.get('thumbheight'),'url':ii.get('url'),'pageUrl':ii.get('descriptionurl'),'description':clean(val(ex,'ImageDescription')),'artistRaw':ex.get('Artist',{}).get('value',''),'artist':clean(val(ex,'Artist')),'credit':clean(val(ex,'Credit')),'license':clean(val(ex,'LicenseShortName')),'licenseUrl':ex.get('LicenseUrl',{}).get('value',''),'usageTerms':clean(val(ex,'UsageTerms')),'dateTimeOriginal':clean(val(ex,'DateTimeOriginal')),'gps':(val(ex,'GPSLatitude')+' '+val(ex,'GPSLongitude')).strip()}
pool=json.loads((C/'all-candidates.json').read_text(encoding='utf-8')); by={x['id']:x for x in pool}
# Kaiping: append Zili Village full category, landscape first
z=json.loads((C/'zili-full.json').read_text(encoding='utf-8'))
zr=[row_from_page(p,'Commons category:Zili Village') for p in z.get('query',{}).get('pages',{}).values()]
zr=[r for r in zr if r['mime']=='image/jpeg']; zr.sort(key=lambda r:(r['width']<r['height'],-(r['width'] or 0)))
seen={r['title'] for r in by['kaiping']['candidates']}
by['kaiping']['candidates']=[r for r in zr if r['title'] not in seen]+by['kaiping']['candidates']
# Tai'an Building: normalize from Commons probe
t=json.loads((ROOT/'research/_probe_tai.json').read_text(encoding='utf-8'))
tr=[row_from_page(p,'Commons category:Tai\'an Building') for p in t.get('query',{}).get('pages',{}).values()]
def tkey(r):
    m=re.search(r'0?(\d+)\.jpg$',r['title']); return (0 if 'Entrance' in r['title'] else 1, int(m.group(1)) if m else 99)
tr.sort(key=tkey); by['taianlou']['candidates']=tr
# Lianzhou Underground River official site: public page images, no open licence stated -> to be flagged unchecked.
off=[('连州地下河溶洞灯光','http://lzdxh.com/static/upload/image/20251017/1760670937837390.jpg'),
     ('连州地下河溶洞灯光（二）','http://lzdxh.com/static/upload/image/20251017/1760670876377433.jpg'),
     ('连州地下河溶洞钟乳石','http://lzdxh.com/static/upload/image/20251017/1760670838494076.jpg'),
     ('连州地下河溶洞灯光步道','http://lzdxh.com/static/upload/image/20251017/1760670671953716.jpg')]
by['lianzhoudixiahe']['candidates']=[{'title':'连州地下河景区官网图片：'+cap,'source':'Official scenic-area website (http://lzdxh.com/)','mime':'image/jpeg','width':None,'height':None,'size':None,'thumburl':u,'url':u,'pageUrl':'http://lzdxh.com/','description':cap,'artistRaw':'','artist':'连州地下河景区官网（页面未署名）','credit':'连州地下河景区官网','license':'授权未确认（官网未声明开放许可）','licenseUrl':'','usageTerms':'未声明开放许可；公开再利用前须先获得权利人许可','dateTimeOriginal':'','gps':'','unconfirmedLicence':True} for cap,u in off]
(C/'candidate-pool.json').write_text(json.dumps(pool,ensure_ascii=False,indent=2),encoding='utf-8')
print({x['id']:len(x['candidates']) for x in pool})
