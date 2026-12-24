import json
from pathlib import Path
R=Path(__tools__ if False else __file__).resolve().parents[1] if '__file__' in dir() else Path('.')
R=Path(r'E:/3D地图/chongqing-guide')
pl=json.loads((R/'data/geo/osm_map_place.json').read_text('utf-8'))['features']
want=['重庆市','渝中区','沙坪坝区','南岸区','武隆区','南川区','奉节县','巫山县','丰都县','大足区','酉阳土家族苗族自治县','解放碑街道','朝天门街道','磁器口街道','芙蓉街道','凤山街道','仙女山镇','巷口镇']
for f in pl:
  n=f['props'].get('name')
  if n in want: print(n,f['props'].get('class'),f['props'].get('rank'),f['points'][0])