# -*- coding: utf-8 -*-
"""Audit the existing Shandong real JPEGs against current Commons source metadata.
Only reads this province's originals. Never generates or edits photographic content.
"""
import concurrent.futures, hashlib, html, json, time, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
SELECT=json.loads((ROOT/'research/selection-and-licence-policy.json').read_text(encoding='utf-8'))['selected']
UA='Shandong20StopOfflineMap/1.0 (media evidence audit; existing local inputs)'
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':UA})
    with urllib.request.urlopen(req,timeout=45) as r:return r.read()
def val(m,k):
    return html.unescape(html.unescape(m.get(k,{}).get('value',''))).replace('<span class="aution"></span>','').strip()
def one(aid, source=None):
    m=json.loads((ROOT/'data/photos/final'/f'{aid}.json').read_text(encoding='utf-8'))
    if source is not None:
        info=source['imageinfo'][0];ex=info['extmetadata'];url=info.get('descriptionurl','');raw=json.dumps(source,ensure_ascii=False).encode()
    else:
        url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':960,'titles':m['title']})
        raw=get(url); data=json.loads(raw); page=next(iter(data['query']['pages'].values())); info=page['imageinfo'][0]; ex=info['extmetadata']
    original=ROOT/'data/photos/final'/f'{aid}.jpg'; b=original.read_bytes()
    with Image.open(original) as im:
        im.load(); size=list(im.size); fmt=im.format; digest=hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()
    with Image.open(original).convert('RGB') as im:
        im.thumbnail((440,300)); im.save(ROOT/'research'/f'{aid}.evidence.jpg',quality=92)
    return {'id':aid,'localJpeg':str(original.relative_to(ROOT)),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'decodedPixelsSha256':digest,'format':fmt,'pixelSize':size,
      'pageUrl':info.get('descriptionurl'),'title':m['title'],'titleMeta':val(ex,'ImageDescription'),'artist':val(ex,'Artist'),'credit':val(ex,'Credit'),'license':val(ex,'LicenseShortName'),'licenseUrl':ex.get('LicenseUrl',{}).get('value',''),'licenseTerms':val(ex,'UsageTerms'),'restrictions':val(ex,'Restrictions'),'dateTimeOriginal':val(ex,'DateTimeOriginal'),'coordinates':val(ex,'GPSLatitude')+' '+val(ex,'GPSLongitude'),
      'sourceApi':url,'sourceResponseSha256':hashlib.sha256(raw).hexdigest(),'commonsThumbUrl':info.get('thumburl'),'metadataFromExistingCopy':m,
      'visualEvidence':str(Path('research')/f'{aid}.evidence.jpg')}
if __name__=='__main__':
    (ROOT/'research').mkdir(exist_ok=True)
    titles='|'.join(json.loads((ROOT/'data/photos/final'/f'{aid}.json').read_text(encoding='utf-8'))['title'] for aid in SELECT)
    url='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':960,'titles':titles})
    raw=get(url); data=json.loads(raw); (ROOT/'research/commons-api-response.json').write_bytes(raw)
    records=[]
    for page in data['query']['pages'].values():
        title=page['title']; records.append(page)
    (ROOT/'research/commons-api-map.json').write_text(json.dumps({p['title']:p for p in records},ensure_ascii=False),encoding='utf-8')
    bytitle={p['title']:p for p in records}
    rows=[one(aid,bytitle[json.loads((ROOT/'data/photos/final'/f'{aid}.json').read_text(encoding='utf-8'))['title']]) for aid in SELECT]
    (ROOT/'research/commons-current.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps([{'id':r['id'],'bytes':r['bytes'],'size':r['pixelSize'],'artist':r['artist'],'license':r['license'],'terms':r['licenseTerms'],'coords':r['coordinates'],'desc':r['titleMeta'][:180]} for r in rows],ensure_ascii=False))
