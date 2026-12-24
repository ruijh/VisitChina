import json,math,gzip,mapbox_vector_tile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
tj=json.loads((R/'data/ofm/tiles.json').read_text('utf-8'))
ts=[t for t in tj['tiles']]; print('tile x range',min(t['x'] for t in ts),max(t['x'] for t in ts),'y range',min(t['y'] for t in ts),max(t['y'] for t in ts),'n',len(ts))
print('dup xy?',len({(t['x'],t['y']) for t in ts}),'files exist',all((R/'data/ofm'/t['file']).exists() for t in ts))
for t in ts:
  raw=(R/'data/ofm'/t['file']).read_bytes()
  if raw[:2]==b'\x1f\x8b': raw=gzip.decompress(raw)
  layers=mapbox_vector_tile.decode(raw)
  for lname in ('place',):
    for f in layers.get(lname,{}).get('features',[]):
      if f['properties'].get('name')=='仙女山街道':
        ex=layers[lname]['extent']; c=f['geometry']['coordinates']; z=t['z']; zz=2**z
        lat=math.degrees(2*math.atan(math.exp(math.pi-2*math.pi*(t['y']+c[1]/ex)/zz))-math.pi/2); lon=(t['x']+c[0]/ex)/zz*360-180
        print('tilefile',t['file'],'xy',t['x'],t['y'],'rawXY',[round(v,1) for v in c],'ext',ex,'->',round(lon,5),round(lat,5))