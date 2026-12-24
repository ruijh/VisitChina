# -*- coding: utf-8 -*-
import requests, time, re
S = requests.Session(); S.headers.update({'User-Agent':'Mozilla/5.0 (compatible; henan-guide-research/1.0; educational photo audit)'})
for u in ['https://commons.wikimedia.org/wiki/File:20260730_Wangwu_Mountain.jpg', 'https://commons.wikimedia.org/w/api.php?action=query&titles=File:20260730_Wangwu_Mountain.jpg&prop=imageinfo&iiprop=url|size|mime|extmetadata&format=json&formatversion=2', 'https://commons.wikimedia.org/w/index.php?search=%E6%AF%94%E5%B9%B2%E5%BA%99&ns6=1&title=Special:MediaSearch&type=image']:
    try:
        r = S.get(u, timeout=20)
        print(r.status_code, len(r.content), r.headers.get('content-type'), u[:90])
        if 'Wangwu' in u and 'wiki/File' in u and r.status_code == 200:
            h = r.text
            for pat in ['CC BY-SA 4.0', 'Windmemories', 'licensetpl', 'artist']:
                print('   contains', pat, pat in h)
    except Exception as e:
        print('ERR', type(e).__name__, str(e)[:60])
    time.sleep(2)
