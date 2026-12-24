import os,json
from PIL import Image
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); man=json.load(open(os.path.join(ROOT,'data','dem','tiles_manifest.json'),encoding='utf-8'))
for t in man['tiles']:
    im=Image.open(os.path.join(ROOT,t['path'])).convert('RGB'); px=list(im.getdata())
    vals=[r*256.0+g+b/256.0-32768.0 for r,g,b in px]
    lo=sum(v<-500 for v in vals); hi=sum(v>3000 for v in vals)
    if lo or hi: print('%d/%d/%d min %.0f max %.0f below-500:%d above3000:%d'%(t['z'],t['x'],t['y'],min(vals),max(vals),lo,hi))
