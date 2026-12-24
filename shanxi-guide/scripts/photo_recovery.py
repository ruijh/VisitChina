# -*- coding: utf-8 -*-
"""Fetch missing named photos through Wikimedia Special:Redirect thumbnails;
also re-verify, never trust presence of a sidecar record."""
from pathlib import Path
import hashlib,json,time,urllib.parse,urllib.request
from PIL import Image
from research_sources import get
ROOT=Path(__file__).resolve().parents[1]
base=json.loads((ROOT/'research/selected_candidates.json').read_text('utf-8'))['items']
rows=json.loads((ROOT/'research/photo_download_validation.json').read_text('utf-8'))['items']
by={x['id']:x for x in base}
by['shanxi_02']={k:v for k,v in by['shanxi_02'].items() if k!='file'}
by['shanxi_16']={'id':'shanxi_16','title':'太行八泉峡峡谷碧水','page':'https://m.chinanews.com/wap/detail/chs/zw/174175.shtml','file_url':'http://www.sx.chinanews.com/2021/0915/U990P8DT20210915190600.jpg','artist':'桑潇（中新网影展署名）；长治市摄影家协会提供','description':'太行八泉峡峡谷碧水','license':'未证实开放许可','license_unverified':True}
for row in rows:
    p=row if row.get('source_verified') else by.get(row['id'],row);pid=p['id'];dest=ROOT/'photos'/'final'/(pid+'.jpg')
    try:
        need=not dest.is_file() or not row.get('original_jpeg_decoded') or row.get('force_redownload')
        if need:
            fn=p['title'].replace('File:','')
            if pid=='shanxi_16':url=p['file_url']
            else:url='https://commons.wikimedia.org/wiki/Special:Redirect/file/'+urllib.parse.quote(fn)+'?width=1280'
            raw=get(url,retries=1);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        with Image.open(dest) as im:
            if im.format!='JPEG':raise ValueError('JPEG required, got '+str(im.format))
            im.load();size=list(im.size);im.thumbnail((1000,1000));im.convert('RGB').save(ROOT/'photos'/'candidates'/(pid+'.jpg'),quality=88)
        p.update({'file':dest.name,'original_bytes':dest.stat().st_size,'original_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'decoded_size':size,'jpeg_decoded_verified':True,'checked':False})
        if need:p['download_url']=url;p['derivative']='1280px Commons thumbnail of source JPEG' if pid!='shanxi_16' else 'news source original'
        p.pop('error',None);p.pop('original_jpeg_decoded',None)
    except Exception as e:
        p['jpeg_decoded_verified']=False;p['error']=repr(e)
    print(pid,p.get('decoded_size'),p.get('error'),flush=True);time.sleep(1)
(ROOT/'research/photo_download_validation.json').write_text(json.dumps({'source':'actual UTF-8 validated JPEG files on disk','items':[by.get(r['id'],r) for r in rows]},ensure_ascii=False,indent=2),encoding='utf-8')
