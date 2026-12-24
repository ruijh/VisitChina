import sys,json
from pathlib import Path
sys.path.insert(0, r"E:\3D地图\beijing-guide\vendor\python")
import numpy as np
from PIL import Image
R=Path(r"E:\3D地图\beijing-guide")
dm=json.load(open(R/"data"/"dem"/"tiles.json",encoding="utf-8"))
for t in dm["tiles"]:
    a=np.asarray(Image.open(R/t["file"]).convert("RGB"),dtype=np.float64)
    e=a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
    print(t["x"],t["y"],"min",round(float(e.min()),1),"max",round(float(e.max()),1),"std",round(float(e.std()),1))
