import os, json, math, numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT,'data','geo')
man = json.load(open(os.path.join(GEO,'dem','tiles-manifest.json'), encoding='utf-8'))
rng = man['range']; x0,x1,y0,y1 = rng['x0'],rng['x1'],rng['y0'],rng['y1']
w=(x1-x0+1)*256; h=(y1-y0+1)*256
mosaic = np.full((h,w), np.nan, dtype=np.float32)
for r in man['results']:
    p = os.path.join(GEO,'dem','tiles','10',str(r['x']),str(r['y'])+'.png')
    a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
    mosaic[(r['y']-y0)*256:(r['y']-y0+1)*256, (r['x']-x0)*256:(r['x']-x0+1)*256] = a[:,:,0]*256 + a[:,:,1] + a[:,:,2]/256 - 32768
print('global min/max', np.nanmin(mosaic), np.nanmax(mosaic))
vals = mosaic[np.isfinite(mosaic)]
for t in [-1000,-100,-10,0,10,20,50]:
    print('frac <', t, round(float((vals < t).mean()),5), 'count', int((vals<t).sum()))
# which tiles contain values < -50?
for r in man['results']:
    a = mosaic[(r['y']-y0)*256:(r['y']-y0+1)*256, (r['x']-x0)*256:(r['x']-x0+1)*256]
    mn = float(a.min())
    if mn < 0:
        ys,xs = np.where(a < 0)
        rr = np.asarray(Image.open(os.path.join(GEO,'dem','tiles','10',str(r['x']),str(r['y'])+'.png')).convert('RGB'))
        print('TILE', r['x'], r['y'], 'min', mn, 'negPixels', int((a<0).sum()), 'sampleRGB', rr[ys[0],xs[0]].tolist(), 'lowestRGB', rr[a.argmin()//256, a.argmin()%256].tolist(), 'bbox lon', r['x']/1024*360-180, (r['x']+1)/1024*360-180)
