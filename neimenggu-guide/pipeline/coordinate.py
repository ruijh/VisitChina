"""GCJ-02 -> WGS84 iterative inverse plus untrusted GeoJSON traversal and XYZ math."""
import math
PI = math.pi
A = 6378245.0
EE = 0.00669342162296594323

def _lat(x, y):
    r = -100.0 + 2.0*x + 3.0*y + .2*y*y + .1*x*y + .2*math.sqrt(abs(x))
    return r + (20*math.sin(6*x*PI) + 20*math.sin(2*x*PI))*2/3 + (20*math.sin(y*PI)+40*math.sin(y/3*PI))*2/3 + (160*math.sin(y/12*PI)+320*math.sin(y*PI/30))*2/3

def _lng(x, y):
    r = 300.0 + x + 2.0*y + .1*x*x + .1*x*y + .1*math.sqrt(abs(x))
    return r + (20*math.sin(6*x*PI)+20*math.sin(2*x*PI))*2/3 + (20*math.sin(x*PI)+40*math.sin(x/3*PI))*2/3 + (150*math.sin(x/12*PI)+300*math.sin(x/30))*2/3

def delta(lng, lat):
    dlat = _lat(lng-105, lat-35); dlng = _lng(lng-105, lat-35)
    rad = lat / 180 * PI
    magic = 1 - EE*math.sin(rad)**2
    sqrt = math.sqrt(magic)
    dlat = (dlat*180)/((A*(1-EE))/(magic*sqrt)*PI)
    dlng = (dlng*180)/(A/sqrt*math.cos(rad)*PI)
    return dlng, dlat

def wgs_to_gcj(lng, lat):
    if lng < 72.004 or lng > 137.8347 or lat < .8293 or lat > 55.8271:
        return lng, lat
    dx, dy = delta(lng, lat)
    return lng+dx, lat+dy

def gcj_to_wgs(lng, lat, epsilon=1e-9):
    # Iteratively solve F(WGS84)=GCJ-02, not one approximate reverse-delta pass.
    x, y = lng-lng, lat-lat
    x = lng; y = lat
    for _ in range(30):
        gx, gy = wgs_to_gcj(x,y)
        dx, dy = lng-gx, lat-gy
        x += dx; y += dy
        if abs(dx) < epsilon and abs(dy) < epsilon: break
    return round(x,8), round(y,8)

def transform_coordinates(value):
    if isinstance(value, list) and len(value)>=2 and all(isinstance(v,(int,float)) for v in value[:2]):
        return list(gcj_to_wgs(*value[:2]))
    if isinstance(value,list): return [transform_coordinates(v) for v in value]
    raise ValueError('invalid GeoJSON coordinate')

def transform_feature_collection(fc):
    if fc.get('type')!='FeatureCollection': raise ValueError('not FeatureCollection')
    result={'type':'FeatureCollection','properties':{'datum':'WGS84','conversion':'iterative inverse of WGS84->GCJ02','sourceDatum':'GCJ-02'},'features':[]}
    for f in fc['features']:
        g=f['geometry']
        if g.get('type') not in ('Polygon','MultiPolygon'): raise ValueError(g.get('type'))
        nf={'type':'Feature','properties':dict(f.get('properties',{})),'geometry':{'type':g['type'],'coordinates':transform_coordinates(g['coordinates'])}}
        for key in ('center','centroid'):
            if key in nf['properties']: nf['properties'][key]=list(gcj_to_wgs(*nf['properties'][key][:2]))
        result['features'].append(nf)
    return result

def lng_lat_to_tile(lng,lat,z):
    n=2**z
    x=(lng+180)/360*n
    y=(1-math.asinh(math.tan(math.radians(max(-85.05112878,min(85.05112878,lat)))))/math.pi)/2*n
    return x,y

def tile_to_lng_lat(x,y,z):
    n=2**z
    return (x/n*360-180, math.degrees(math.atan(math.sinh(math.pi*(1-2*y/n)))))

def tile_bbox(x,y,z):
    west,north=tile_to_lng_lat(x,y,z); east,south=tile_to_lng_lat(x+1,y+1,z)
    return west,south,east,north
