
import urllib.request, json, ssl, time
def get(url, timeout=25, method='GET'):
    req = urllib.request.Request(url, method=method, headers={'User-Agent':'henan-guide-research/1.0 (data verification)'})
    t=time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read(4000) if method=='GET' else b''
            return r.status, r.headers.get('content-type'), len(b), round(time.time()-t,1), r.geturl()
    except Exception as e:
        return 'ERR', str(e)[:120], 0, round(time.time()-t,1), ''
for u in ['https://geo.datav.aliyun.com/areas_v3/bound/410000.json',
          'https://tiles.openfreemap.org/planet',
          'https://commons.wikimedia.org/w/api.php?action=query&meta=siteinfo&format=json',
          'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/10/822/398.png',
          'https://zh.wikipedia.org/api/rest_v1/page/summary/%E9%BE%99%E9%97%A8%E7%9F%B3%E7%AA%9F']:
    print(get(u)[:4], u[:90])
