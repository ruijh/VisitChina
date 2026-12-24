# -*- coding: utf-8 -*-
"""Transform only explicitly GCJ-02 sourced POIs; retain evidence, no inferred entry claims."""
import json,math
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def xy(x,y):
 t=-100+2*x+3*y+.2*y*y+.1*x*y+.2*math.sqrt(abs(x))
 t+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3
 t+=(20*math.sin(y*math.pi)+40*math.sin(y/3*math.pi))*2/3
 t+=(160*math.sin(y/12*math.pi)+320*math.sin(y*math.pi/30))*2/3
 u=300+x+2*y+.1*x*x+.1*x*y+.1*math.sqrt(abs(x))
 u+=(20*math.sin(6*x*math.pi)+20*math.sin(2*x*math.pi))*2/3
 u+=(20*math.sin(x*math.pi)+40*math.sin(x/3*math.pi))*2/3
 u+=(150*math.sin(x/12*math.pi)+300*math.sin(x/30*math.pi))*2/3
 return t,u
def convert(lon,lat):
 for _ in range(5):
  p,q=xy(lon-105,lat-35);r=math.radians(lat);sm=1-0.00669342162296594323*math.sin(r)**2
  lon-=(q*180)/(6378245*0.993306578034056057*math.sqrt(sm)**3*math.pi)
  lat-=(p*180)/(6378245/math.sqrt(sm)*math.cos(r)*math.pi)
 return lon,lat
lon,lat=convert(117.378132,40.13139)
ev={'sourcePoint':{'lng':117.378132,'lat':40.13139,'datum':'GCJ-02','publicPoiId':'B00160DTOF','url':'https://www.roamhomeland.com/spot/821'},'coordinateTransformation':'GCJ-02 to WGS84, 5 fixed-point iterations with standard A/EE','wgs84':{'lng':round(lon,7),'lat':round(lat,7)},'notAnEntrance':True}
(R/'research/jizhou-cave-coord-transform.json').write_text(json.dumps(ev,ensure_ascii=False,indent=2),encoding='utf-8')
print(ev)
