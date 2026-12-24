# -*- coding: utf-8 -*-
import probe_dem as q
import numpy as np
import json
from pathlib import Path
v=q.vals
result={
 "sourceTilesDecodeMin":float(q.mosaic.min()),
 "sourceTilesDecodeMax":float(q.mosaic.max()),
 "provinceGridMin":float(v.min()),"provinceGridMax":float(v.max()),
 "sampleCount":int(v.size),"belowZero":int((v<0).sum()),"belowMinus100":int((v<-100).sum()),
 "note":"Negative Terrarium source pixels are confined to a very small fraction (also present outside Hunan); preserve originals. Reuse Hubei pipeline repair/clipping as appropriate for the later Hunan build.",
 "checks":{"Hupingshan":1966.64,"Lingfeng":2033.98,"Zhurong":1215.06,"Changsha":54.23,"Dongting":31.65},
}
path=Path(r'E:/3D地图/hunan-guide/research/geo-sources.json')
d=json.loads(path.read_text(encoding='utf-8'))
d["commonBbox"]["description"]="Working WGS84 bbox with margin, shared by OSM feature selection and DEM tile coverage parameters. Corner Web Mercator tile coverage is checked by x/y indices rather than forcing rectangular longitude bounds."
d["osm"]["geometryOrder"]=["place","water","waterway","water_name","mountain_peak","park"]
d["osm"]["duplicateNote"]="OpenMapTiles zoom-10 features may be repeated at shared tile edges/overpaste buffers. This is the same unmerged flat features input contract as the reference builder; no synthetic geometry or other-province content was introduced."
d["osm"]["coverageVerification"]={"primaryWaterNames":{"长江":"长江","湘江":"湘江","资江":"资水 (source name)","沅江":"沅江","澧水":"澧水"},"dongtingNamedFeatures":9,"xiangxiSeat":"吉首市","majorPeaks":["祝融峰 1290m","天门山 1519m","天子山 (no ele in source)","壶瓶山 2099m","酃峰 2115m","韭菜岭 2010m","苏宝顶 1934m","岳麓山 301m"],"parkExamples":["武陵源风景名胜区","崀山","南岳衡山","莽山国家森林公园","张家界天门山国家森林公园"]}
d["dem"]["decodedRgbBytes"]=q.mosaic.nbytes
d["dem"]["decodedFloat32MosaicBytes"]=q.mosaic.nbytes
d["dem"]["validation"]=result
path.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
print("Core source record written; other project files are untouched.")
