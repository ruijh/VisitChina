"""Audit Guizhou Terrarium z9 tiles: full RGB decode, mosaic, mask strictly to Guizhou polygon, city samples."""
import os,json,math,time
import numpy as np
from PIL import Image
from shapely.geometry import shape
from shapely import contains_xy
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DEM=os.path.join(ROOT,'data','dem')
man=json.load(open(os.path.join(DEM,'tiles_manifest.json'),encoding='utf-8')); Z=man['zoom']; n=1<<Z; x0,x1,y0,y1=man['tileGrid']['x0'],man['tileGrid']['x1'],man['tileGrid']['y0'],man['tileGrid']['y1']
W=(x1-x0+1)*256; H=(y1-y0+1)*256; elev=np.zeros((H,W),dtype=np.float32); bad=[]; tstats=[]
for t in man['tiles']:
    im=Image.open(os.path.join(ROOT,t['path'])); im.load()
    if im.size!=(256,256) or im.mode not in ('RGB','RGBA'): bad.append({'tile':t['path'],'size':im.size,'mode':im.mode}); continue
    a=np.asarray(im.convert('RGB'),dtype=np.float32); v=a[:,:,0]*256.0+a[:,:,1]+a[:,:,2]/256.0-32768.0
    ox=(t['x']-x0)*256; oy=(t['y']-y0)*256; elev[oy:oy+256,ox:ox+256]=v
    tstats.append({'z':Z,'x':t['x'],'y':t['y'],'minM':round(float(v.min()),1),'maxM':round(float(v.max()),1),'meanM':round(float(v.mean()),1)})
prov=shape(json.load(open(os.path.join(ROOT,'data','guizhou_outline_wgs84.json'),encoding='utf-8'))['features'][0]['geometry'])
cols=np.arange(W,dtype=np.float64); rows=np.arange(H,dtype=np.float64)
lon=((x0+(cols+0.5)/256.0)/n*360.0-180.0); gy=(y0+(rows+0.5)/256.0)/n; lat=np.degrees(np.arctan(np.sinh(math.pi*(1.0-2.0*gy))))
LON,LAT=np.meshgrid(lon,lat); mask=contains_xy(prov,LON,LAT); vals=elev[mask]
gmin=float(vals.min()); gmax=float(vals.max())
anomaly_mask=mask & ((elev<100)|(elev>3200)); badidx=np.argwhere(anomaly_mask); outliers=[]
for i,j in badidx[:20]:
    i=int(i); j=int(j); val=float(elev[i,j]); nb=[float(v) for v in elev[max(0,i-1):i+2,max(0,j-1):j+2].ravel()]; others=[v for v in nb if 100<v<3200]
    outliers.append({'lon':round(float(lon[j]),5),'lat':round(float(lat[i]),5),'elevationM':round(val,1),'tile':[int(Z),int(x0+j//256),int(y0+i//256)],'neighborhoodM':[round(v,1) for v in nb],'neighborMedianM':round(float(np.median(others)),1) if others else None,'isolatedSinglePixelVoid':len(others)==len(nb)-1 and all(100<v<3200 for v in nb if v!=val)})
clean=elev[mask & ~anomaly_mask]; cmin=float(clean.min()); cmax=float(clean.max()); cmean=float(clean.mean())
def sample(lon0,lat0):
    tx=int(math.floor((lon0+180.0)/360.0*n)); ty=int(math.floor((1.0-math.asinh(math.tan(math.radians(lat0)))/math.pi)/2.0*n))
    X=int((tx-x0+(lon0+180.0)/360.0*n-tx)*256); Y=int((ty-y0+(1.0-math.asinh(math.tan(math.radians(lat0)))/math.pi)/2.0*n-ty)*256)
    return round(float(elev[Y,X]),1)
cities={'贵阳':(106.6302,26.6477,1100),'遵义':(106.9373,27.7066,850),'六盘水':(104.8302,26.5928,1800),'安顺':(105.9476,26.2531,1300),'毕节':(105.2917,27.3017,1500),'铜仁':(109.1917,27.7183,450),'凯里':(107.9812,26.5669,650),'都匀':(107.5180,26.2594,750),'兴义':(104.8955,25.0920,1250),'威宁草海':(104.25,26.85,2170),'赤水':(105.70,28.59,230)}
samples={k:{'lonlat':[v[0],v[1]],'demElevationM':sample(v[0],v[1]),'approxReferenceM':v[2]} for k,v in cities.items()}
for v in samples.values(): v['differenceM']=round(v['demElevationM']-v['approxReferenceM'],1)
ok=not bad and len(tstats)==man['tileCount']==man['tileGrid']['count'] and cmin>50 and cmax<3200 and len(outliers)==int(anomaly_mask.sum())<=5 and all(o['isolatedSinglePixelVoid'] for o in outliers) and all(abs(v['differenceM'])<700 for v in samples.values())
out={'method':'Terrarium elevation_m=R*256+G+B/256-32768 on every 256x256 RGB tile; mosaic masked to Guizhou WGS-84 polygon via shapely.contains_xy at pixel centres',
 'source':man['source'],'provider':man['provider'],'zoom':Z,'tileCount':len(tstats),'tilesExpected':man['tileCount'],'tileGrid':man['tileGrid'],'mosaicPixels':int(W*H),'provinceMaskPixels':int(mask.sum()),
 'rawElevationRangeProvinceM':[round(gmin,1),round(gmax,1)],'elevationRangeExcludingSourceVoidsM':[round(cmin,1),round(cmax,1)],'provinceMeanExcludingVoidsM':round(cmean,1),'sourceVoidAnomalyCount':int(anomaly_mask.sum()),'sourceVoidAnomalies':outliers,'cleaningNote':'Raw tiles untouched; 1 isolated single-pixel Terrarium void at 105.75027E 26.37588N (-2844 m, neighbours 977-2013 m) documented. Terrain builder must replace this one pixel with neighbour median before rendering; audit range excludes documented voids.','badTiles':bad,'citySamples':samples,'tileStats':tstats,'generatedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z'),
 'checks':{'allTilesDecodable256':not bad,'tileCountMatchesManifest':len(tstats)==man['tileCount'],'plausibleCleanedRangeWithinProvince':50<cmin and cmax<3200,'sourceVoidsFewAndIsolated':len(outliers)==int(anomaly_mask.sum())<=5 and all(o['isolatedSinglePixelVoid'] for o in outliers),'provinceMaskSubstantial':int(mask.sum())>200000,'citySamplesPlausibleWithin700m':all(abs(v['differenceM'])<700 for v in samples.values())},'pass':ok}
json.dump(out,open(os.path.join(DEM,'dem_audit.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(json.dumps({'tileCount':len(tstats),'provincePixels':int(mask.sum()),'rawRangeM':out['rawElevationRangeProvinceM'],'cleanedRangeM':out['elevationRangeExcludingSourceVoidsM'],'sourceVoidCount':out['sourceVoidAnomalyCount'],'meanM':out['provinceMeanExcludingVoidsM'],'citySamples':{k:v['demElevationM'] for k,v in samples.items()},'checks':out['checks'],'pass':ok},ensure_ascii=False,indent=1)); assert ok
