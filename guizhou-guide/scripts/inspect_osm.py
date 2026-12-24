import os,json,mapbox_vector_tile as m
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','osm','tiles','10_814_432.pbf')
b=open(p,'rb').read(); d=m.decode(b,y_coord_down=True)
print('layers',list(d.keys()))
for k,v in d.items():
    fs=v.get('features',[]); print(k,'extent',v.get('extent'),'n',len(fs),'samples',[(f.get('geometry',{}).get('type'),f.get('properties',{}).get('name'),f.get('properties',{}).get('class')) for f in fs[:3]])
pl=d.get('place',{}).get('features',[])
for f in pl:
    pr=f.get('properties',{})
    if pr.get('name') in ('贵阳','遵义','安顺','凯里','都匀','兴义','毕节','铜仁','六盘水') or pr.get('name:zh') in ('贵阳','遵义','安顺','凯里','都匀','兴义','毕节','铜仁','六盘水'):
        print('CITY',pr.get('name'),pr.get('name:zh'),pr.get('class'),pr.get('rank'),f.get('geometry'))
