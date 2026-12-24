# -*- coding: utf-8 -*-
# 参数化代码复制，仅在同盘生成器读写表内文件；目标拥有独立本省输入与构建输出。
import os,json
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
base=open(os.path.join(ROOT,"scripts","terrain-base.txt"),encoding="utf-8").read()
end=base.index("# 景点主配置定义站点与图层")
text=base[:end]
replacements=[("湖北","江西"),("hubei","jiangxi"),("17 个行政单元","11 个行政单元"),("INPUT","NEWINPUT")]
for a,b in replacements: text=text.replace(a,b)
repl=[
("choices=['jiangxi']", "choices=['jiangxi']"),
("EXPECTED_STATIONS = 20","EXPECTED_STATIONS = 19"),
("108.35, lng1=116.15, lat0=28.9, lat1=33.45","113.4, lng1=118.7, lat0=24.25, lat1=30.15"),
("31.05, 19.0","27.0, 16.0"),("RELIEF = 12.0","RELIEF = 12.5"),("ELEV_MAX = 3105.0","ELEV_MAX = 2158.0"),
("choices=['jiangxi'], default='jiangxi'","choices=['jiangxi'], default='jiangxi'")]
for a,b in repl: text=text.replace(a,b)
text+=open(os.path.join(ROOT,"scripts","junction-individual.py"),encoding="utf-8").read()+base[base.index("# ---------------------------------------------------------------- 底图预览"):]
text=text.replace("RELIEF = 12","RELIEF = 12.5")
open(os.path.join(ROOT,"scripts","build_data.py"),"w",encoding="utf-8",newline="").write(text)
print("clean generated build_data.py",len(text))
