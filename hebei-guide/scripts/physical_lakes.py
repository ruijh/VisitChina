from pathlib import Path
root=Path(__file__).resolve().parents[1]
refs=root/'data/geo/osm_water_refs.json'
print('REAL_WATER_REF_SOURCE_IN_PROGRESS:'+str(refs.exists()),flush=True)
# 素材需要真实way闭合坐标；湖泊不可从城市中心或等高线任意生成。
