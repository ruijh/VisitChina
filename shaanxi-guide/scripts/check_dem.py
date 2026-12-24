import json,io,numpy as np,math
from PIL import Image
B=r'E:\3D地图\shaanxi-guide\data\raw\dem\z10'
m=json.load(open(r'E:\3D地图\shaanxi-guide\data\dem\dem-manifest.json',encoding='utf-8'))
low=sorted(m['tiles'],key=lambda t:t['min'])[:4]; print('lowest tiles',[(t['x'],t['y'],t['min'],t['max'],t['mean']) for t in low])
def elev(lon,lat):
    z=10; fx=(lon+180)/360*(1<<z); fy=(1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*(1<<z)
    tx,ty=int(fx),int(fy); px,py=int((fx-tx)*256),int((fy-ty)*256)
    a=np.asarray(Image.open(B+'/%d/%d.png'%(tx,ty)).convert('RGB'),dtype=float); v=a[py,px]; return round(v[0]*256+v[1]+v[2]/256-32768,1)
for n,lo,la in [('XiAn',108.94,34.34),('Taibai',107.767,33.955),('YanAn',109.49,36.60),('Yulin',109.73,38.28),('Hanzhong',107.03,33.07)]: print(n,elev(lo,la))
