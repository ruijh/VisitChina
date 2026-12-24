import os,json,glob
import mapbox_vector_tile as mvt
B=r'E:\3D地图\shaanxi-guide\data\raw\osm\z10'
fs=glob.glob(B+'/*/*.pbf'); print('files so far',len(fs))
fs.sort(key=os.path.getsize,reverse=True)
for p in fs[:1]:
    d=mvt.decode(open(p,'rb').read(),y_coord_down=True)
    print('tile',p[-12:],'bytes',os.path.getsize(p))
    for k,v in d.items():
        fs2=v['features']; pr=fs2[0]['properties'] if fs2 else {}; gt={}
        for f in fs2: gt[f['geometry']['type']]=gt.get(f['geometry']['type'],0)+1
        print(' ',k,'n',len(fs2),'extent',v.get('extent'),'types',gt,'sampleProps',list(pr.keys())[:14])
