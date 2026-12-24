"""Traceable HTTP transfer. Never report error responses as obtained data."""
from pathlib import Path
import hashlib,json,time,urllib.request
ROOT=Path(__file__).resolve().parents[1]
def sha256_bytes(data):return hashlib.sha256(data).hexdigest()
def request(url,timeout=90,attempts=3):
    headers={'User-Agent':'NeimengguOfflineMap/1.0 (geographic research and attribution inventory)'}
    last=None
    for i in range(attempts):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=timeout) as r:
                data=r.read()
                return data,dict(r.headers.items()),r.status,r.url
        except Exception as exc:
            last=repr(exc)
            if i+1<attempts:time.sleep(1.5*(i+1))
    raise RuntimeError(f"GET failed:流下失败 {url}; {last}")
def download(url,destination,timeout=90,attempts=3):
    data,headers,status,final=request(url,timeout,attempts)
    if status!=200:raise RuntimeError(f"HTTP {status}: {url}")
    destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(data)
    return{'url':url,'final_url':final,'status':status,'bytes':len(data),'sha256':sha256_bytes(data),'headers':headers,'file':str(destination.relative_to(ROOT)).replace('\\','/')}
