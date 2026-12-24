# -*- coding: utf-8 -*-
"""Fetch Commons candidates; keep all output below photos/. Resumable network fetch."""
import json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent
UA = 'gansu-guide-research/1.0 (educational; Commons metadata and photo verification)'
SITES = [
('mogao','Dunhuang','Mogao Caves exterior', ['Mogao Caves','莫高窟']),
('mingsha','Dunhuang','Crescent Lake Dunhuang', ['Crescent Lake Dunhuang','月牙泉 敦煌']),
('yangguan','Dunhuang','Yang Pass ruins', ['Yang Pass','阳关 敦煌']),
('yumen','Dunhuang','Yumen Pass ruins', ['Yumen Pass','玉门关 遗址']),
('yadan','Dunhuang','Yardang National Geopark', ['Yardang National Geopark','敦煌 雅丹']),
('jiayuguan','Jiayuguan','Jiayuguan Fort', ['Jiayuguan Fort','嘉峪关 关城']),
('zhangye','Zhangye','Zhangye Danxia landform', ['Zhangye Danxia','张掖 七彩丹霞']),
('mati','Zhangye','Mati Temple grottoes', ['Mati Temple','马蹄寺 石窟']),
('zhangye_dafo','Zhangye','Dafo Temple Zhangye', ['Dafo Temple Zhangye','张掖 大佛寺']),
('wuwei_leitai','Wuwei','Leitai Tomb Wuwei', ['Leitai Wuwei','雷台 汉墓 武威']),
('tiantishan','Wuwei','Tiantishan Grottoes', ['Tiantishan','天梯山 石窟']),
('yellow_stone','Jingtai','Yellow River Stone Forest', ['Yellow River Stone Forest','黄河 石林 景泰']),
('bingling','Yongjing','Bingling Temple grottoes', ['Bingling Temple','炳灵寺 石窟']),
('gansu_museum','Lanzhou','Gansu Provincial Museum', ['Gansu Provincial Museum','甘肃省博物馆']),
('yellow_river','Lanzhou','Yellow River Mother sculpture', ['Yellow River Mother sculpture','黄河 母亲 兰州']),
('maiji','Tianshui','Maijishan Grottoes', ['Maijishan Grottoes','麦积山 石窟']),
('kongtong','Pingliang','Kongtong Mountain', ['Kongtong Mountain','崆峒山']),
('guan_egou','Tanchang','Guanegou', ['Guanegou','官鹅沟']),
('labrang','Xiahe','Labrang Monastery', ['Labrang Monastery','拉卜楞寺']),
('zhagana','Diebu','Zhagana', ['Zhagana','扎尕那'])]

def fetch(url, dest=None, timeout=90):
    req=urllib.request.Request(url, headers={'User-Agent': UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req,timeout=timeout) as response:
                data=response.read()
            if dest:
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(data)
            return data
        except Exception as e:
            print('RETRY',attempt+1,url,str(e),flush=True)
            time.sleep(2+attempt*3)
    return None

def api(params):
    data=fetch('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params))
    return json.loads(data.decode('utf-8')) if data else {}

def clean(s):
    s=re.sub('<[^>]*>', ' ', s or '')
    return ' '.join(s.split())

def main():
    only=set(sys.argv[1:])
    candidates_path=ROOT/'candidates.json'
    store=json.loads(candidates_path.read_text('utf-8')) if candidates_path.exists() else {}
    for sid,city,target,queries in SITES:
        if only and sid not in only: continue
        seen={}
        for query in queries:
            payload=api({'action':'query','generator':'search','gsrsearch':query,'gsrnamespace':6,'gsrlimit':10,
                         'prop':'imageinfo','iiprop':'url|size|mime|extmetadata','iiurlwidth':1800,'format':'json','formatversion':2})
            for p in payload.get('query',{}).get('pages',[]):
                ii=(p.get('imageinfo') or [{}])[0]
                if ii.get('mime') not in ('image/jpeg','image/png') or ii.get('width',0)<400 or ii.get('height',0)<400: continue
                em=ii.get('extmetadata',{})
                v=lambda k: clean(em.get(k,{}).get('value',''))
                seen[p['title']]={
                    'page':ii.get('descriptionurl',''), 'title':p['title'], 'width':ii.get('width'), 'height':ii.get('height'),
                    'artist':v('Artist'), 'license':v('LicenseShortName') or '授权情况未确认',
                    'license_url':em.get('LicenseUrl',{}).get('value',''), 'desc':v('ImageDescription'),
                    'credit':v('Credit'), 'url':ii.get('thumburl') or ii.get('url'), 'original':ii.get('url'),
                    'local_candidate':'', 'query':query}
            time.sleep(.4)
        old=store.get(sid,[])
        for item in old:
            if item['title'] not in seen: seen[item['title']]=item
        store[sid]=list(seen.values())[:20]
        candidates_path.write_text(json.dumps({'items':store},ensure_ascii=False,indent=2),encoding='utf-8')
        (ROOT/'candidates'/sid).mkdir(parents=True,exist_ok=True)
        for n,item in enumerate(store[sid]):
            ext='.png' if '.png' in item['original'].lower().split('?')[0][-6:] else '.jpg'
            dest=ROOT/'candidates'/sid/(str(n).zfill(2)+ext)
            if dest.exists(): item['local_candidate']=str(dest.relative_to(ROOT)).replace('\\','/'); continue
            thumb=item['url'].replace('/1800px-','/800px-') if '/1800px-' in item['url'] else item['url']
            if fetch(thumb,dest): item['local_candidate']=str(dest.relative_to(ROOT)).replace('\\','/')
            time.sleep(.3)
        candidates_path.write_text(json.dumps({'items':store},ensure_ascii=False,indent=2),encoding='utf-8')
        print('DONE',sid,len(store[sid]),flush=True)
if __name__=='__main__': main()
