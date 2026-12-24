import re
src=r'E:\3D地图\jiangsu-guide\scripts\process_osm.py'
dst=r'E:\3D地图\guangxi-guide\scripts\process_osm.py'
t=open(src,encoding='utf-8').read()
t=t.replace('Jiangsu','Guangxi').replace('jiangsu','guangxi').replace('江苏','广西').replace('33.2','23.7')
cities='["南宁市","柳州市","桂林市","梧州市","北海市","防城港市","钦州市","贵港市","玉林市","百色市","贺州市","河池市","来宾市","崇左市"]'
t=re.sub(r'for nm in \[[^\]]+\]:','for nm in '+cities+':',t)
for k,v in [('place',124121),('water',5514),('waterway',1881),('water_name',499),('mountain_peak',2535),('park',1442)]:
    t=re.sub(r'("layers"\["'+k+r'"\] = \{"decoded": )\d+', r'\g<1>'+str(v), t)
open(dst,'w',encoding='utf-8').write(t)
print('adapted',len(t))
