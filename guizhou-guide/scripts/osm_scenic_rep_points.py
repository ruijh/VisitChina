import os,json
from shapely.geometry import shape
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); L=os.path.join(ROOT,'data','osm','layers')
targets=['大韭菜坪','乌蒙','草原','百里杜鹃','小七孔','万峰林','龙宫','韭菜坪','马岭河','黄果树','赤水','织金洞','天河潭','梵净山','加榜']
for layer in ['park','mountain_peak','water','place']:
    d=json.load(open(os.path.join(L,layer+'.json'),encoding='utf-8'))['features']; seen=set()
    for f in d:
        nm=str(f['properties'].get('name') or ''); 
        if not any(t in nm for t in targets): continue
        g=shape(f['geometry']); key=(nm,g.geom_type,round(g.centroid.x,4),round(g.centroid.y,4))
        if key in seen: continue
        seen.add(key); rp=g.representative_point() if g.geom_type!='Point' else g
        km=g.area*111.32*110.574*0.81 if g.geom_type!='Point' else 0
        print(layer,'|',nm,'|',f['properties'].get('class'),f['properties'].get('subclass'),f['properties'].get('ele'),'|',g.geom_type,'rep',round(rp.x,5),round(rp.y,5),'centroid',round(g.centroid.x,5),round(g.centroid.y,5),'bounds',[round(v,3) for v in g.bounds],'areaDeg2',round(g.area,5))
