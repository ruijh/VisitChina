from pathlib import Path
import json
d=json.loads(Path(r'E:\3D地图\tianjin-guide\data\boundary\original\120000.gcj02.json').read_text(encoding='utf-8'))
g=d['features'][0]['geometry'];x=g['coordinates'];n=0
while isinstance(x,list):
 print(n,type(x),len(x),str(x[:1])[:240]);x=x[0];n+=1
print('point',x)
