# -*- coding: utf-8 -*-
"""Low-rate Wikimedia thumbnail derivatives, linked to unmoved source records.
Failed original downloads are not fabricated or registered as checked photos."""
from pathlib import Path
from urllib.parse import quote
import hashlib,json,time
from PIL import Image
from research_sources import get
ROOT=Path(__file__).resolve().parents[1]
rows=json.loads((ROOT/'research/photo_download_validation.json').read_text('utf-8'))['items']
for p in rows:
    dest=ROOT/'photos'/'final'/(p['id']+'.jpg')
    if dest.is_file():continue
    fn=p['title'].replace('File:','')
    if p['id']=='shanxi_16':urllib=p['file_url']
    else:
        md5=hashlib.md5(fn.replace(' ','_').encode()).hexdigest()
        filename=quote(fn.replace(' ','_'))
        urllib='https://upload.wikimedia.org/wikipedia/commons/thumb/'+md5[0]+'/'+md5[:2]+'/'+filename+'/128.logopy'.replace('128.logopy','1280px-'+filename)
    try:
        b=get(urllib,retries=2)
        import io
        im=Image.open(io.BytesIO(b))
        if im.format!='JPEG':raise ValueError('Not JPEG: '+str(im.format))
        im.load();dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
        thumb=im.copy();thumb.thumbnail((1000,1000));thumb.convert('RGB').save(ROOT/'photos'/'candidates'/(p['id']+'.jpg'),quality=86)
        p.update({'file':dest.name,'originalfile':dest.name,'original_bytes':len(b),'original_sha256':hashlib.sha256(b).hexdigest(),'download_url':urllib,'decoded_size':list(im.size),'original_jpeg_decoded':True,'derivative':'1280px Wikimedia server thumbnail of source JPEG' if p['id']!='shanxi_16' else 'News JPEG original','checked':False})
    except Exception as e:p['error']=repr(e)
    print(p['id'],p.get('decoded_size'),p.get('error'),flush=True)
    (ROOT/'research/photo_download_validation.json').write_text(json.dumps({'note':'Downloaded and decoded. checked stays false until vision evidence.','items':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    time.sleep(2)
