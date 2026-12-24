import os,json,mapbox_vector_tile as m,collections
root=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'data','osm')
man=json.load(open(os.path.join(root,'tiles_manifest.json'),encoding='utf-8'))
names=collections.Counter(); has=collections.Counter()
for t in man['tiles']:
    b=open(os.path.join(os.path.dirname(root),'..',t['path']),'rb').read(); d=m.decode(b,default_options={'y_coord_down':True})
    for k,v in d.items():
        names[k]+=len(v.get('features',[])); has[k]+=1
print('layer feature totals',dict(names)); print('tiles per layer',dict(has))
