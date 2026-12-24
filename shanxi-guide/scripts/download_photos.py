# -*- coding: utf-8 -*-
from pathlib import Path
import concurrent.futures,hashlib,json,sys,time
from PIL import Image
from research_sources import get
ROOT=Path(__file__).resolve().parents[1]
items=json.loads((ROOT/'research/selected_candidates.json').read_text('utf-8'))['items']
if '--retry' in sys.argv:
    items.append({'id':'shanxi_16','title':'太行八泉峡峡谷碧水','page':'https://m.chinanews.com/wap/detail/chs/zw/174175.shtml','file_url':'http://www.sx.chinanews.com/2021/0915/U990P8DT20210915190600.jpg','artist':'长治市摄影家协会；网页标注「桑潇 摄」（此图图片来自新闻页图集）','license':'未证实开放许可；不得将checked解释为另行商业授权','description':'太行八泉峡峡谷碧水','checked':False,'license_unverified':True})
def one(p):
    dest=ROOT/'photos'/'final'/(p['id']+'.jpg');dest.parent.mkdir(parents=True,exist_ok=True)
    try:
        b=dest.read_bytes() if dest.is_file() else get(p['file_url']);dest.write_bytes(b)
        dest.with_suffix('.thumb.jpg').write_bytes(b[:0])
        p.update({'file':dest.name,'originalfile':dest.name,'original_bytes':len(b),'original_sha256':hashlib.sha256(b).hexdigest(),'original_jpeg_decoded':False,'checked':False})
        with Image.open(dest) as im:
            assert im.format=='JPEG';im.load();im.thumbnail((1000,1000));im.convert('RGB').save(dest.parent.parent/'candidates'/(p['id']+'.jpg'),quality=88)
            p['decoded_size']=list(im.size);p['original_jpeg_decoded']=True
        print('JPEG',p['id'],p['decoded_size'],p['license'],flush=True)
    except Exception as e:p['error']=repr(e);print('FAIL',p['id'],repr(e),flush=True)
    return p
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:rows=list(ex.map(one,items))
(ROOT/'research/photo_download_validation.json').write_text(json.dumps({'note':'Downloaded and decoded; NOT yet image-verified or separately commercially licensed.','items':rows},ensure_ascii=False,indent=2),encoding='utf-8')
print('count',sum(x.get('original_jpeg_decoded',False) for x in rows),'/',len(rows))
