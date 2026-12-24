# -*- coding: utf-8 -*-
import ast
from pathlib import Path

BASE = Path(__file__).resolve().parent
PALETTE = '''stops = [
    (0, (176, 165, 120)), (500, (189, 184, 123)), (1200, (176, 193, 127)), (2000, (164, 178, 114)),
    (2800, (175, 166, 112)), (3600, (185, 156, 118)), (4600, (204, 186, 158)), (ELEV_MAX, (239, 225, 205))
]
'''
for province in ('sichuan', 'gansu'):
    path = BASE / (province + '-guide') / 'scripts' / 'build_data.py'
    code = path.read_text(encoding='utf-8')
    # 采用本任务已立即加载的目标源码行；缺一行即中止，不做虚空替换。
    start = code.index('    for a in ATTRACTIONS:', code.index('attractions = []')) if False else None
    lines = code.splitlines(keepends=True)
    for idx, text in enumerate(lines):
        if text.strip() == "lat = f.get('lat', a.get('lat'))":
            lines[idx:idx+4] = [
                "    if a['id'] not in coords:
",
                "        sys.exit('缺少逐站核验代表点，不允许空白补齐：' + a['id'])
",
                "    lat, lng = coords[a['id']]['lat'], coords[a['id']]['lng']
",
                "    try:
",
            ]
            break
    else:
        if "lat, lng = coords[a['id']]['lat'], coords[a['id']]['lng']" not in code:
            raise RuntimeError(province + ': 未找到坐标替代段')
    code = ''.join(lines)
    code = code.replace('神农顶', '贡嘎山' if province == 'sichuan' else '团结峰')
    code = code.replace('四川 BBOX', '本省 BBOX').replace('甘肃 BBOX', '本省 BBOX')
    code = code.replace('四川范围', '本省范围').replace('甘肃范围', '本省范围')
    code = code.replace("coord_source = (c.get('coordSource') or coord_source) + '；coords.json 精确覆盖（WGS84）'", "coord_source = c.get('coordSource') or coord_source")
    code = code.replace("coords.json 为 worker 合并后的精确覆盖", "coords.json 为本目录核验的代表点")
    if "len(meta['tiles']) != (tx1-tx0+1)" not in code:
        code = code.replace("n = 2 ** Z
print('高程拼图'", "if len(meta['tiles']) != (tx1-tx0+1)*(ty1-ty0+1):
    sys.exit('高程瓦片矩形不完整')
if Z != 9:
    sys.exit('独立构建使用z9')
n = 2 ** Z
print('高程拼图'")
    if province == 'gansu':
        p0 = code.index('stops = [
    (0, (36,')
        p1 = code.index(']
# 高程瓦片', p0) + 2
        code = code[:p0] + PALETTE + code[p1:]
        preview = "{'preview_south.jpg': (98.8, 38.1, 104.4, 40.4), 'preview_center.jpg': (102.2, 33.8, 106.8, 37.6)}"
    else:
        preview = "{'preview_south.jpg': (100.6, 28.5, 104.9, 31.6), 'preview_center.jpg': (102.8, 30.5, 105.8, 33.4)}"
    code = code.replace("{'preview_south.jpg': (109.9, 29.0, 112.2, 30.6), 'preview_center.jpg': (112.0, 29.8, 115.2, 31.8)}", preview)
    ast.parse(code)
    path.write_text(code, encoding='utf-8', newline='
')
    print(province, 'builder syntax PASS; mandatory coords and real assets enforced')
