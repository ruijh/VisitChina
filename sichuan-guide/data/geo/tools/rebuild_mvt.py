"""Decode cached planet tiles using mapbox-vector-tile, preserving MVT source."""
import gzip
import json
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS / 'vendor'))
import mapbox_vector_tile

from geo_utils import ROOT, WORK, bbox_dict, load_json, sha256, write_json


def project(x, y, z, tile_x, tile_y, extent):
    import math
    lon = (tile_x + x / extent) / (2 ** z) * 360.0 - 180.0
    a = math.pi * (1.0 - 2.0 * (tile_y + y / extent) / (2 ** z))
    lat = math.degrees(math.atan(math.sinh(a)))
    return [lon, lat]


def coords(geom, transform):
    kind = geom['type']
    c = geom['coordinates']
    if kind == 'Point': return transform(c)
    if kind in ('LineString', 'MultiPoint'):
        return [transform(p) for p in c]
    if kind in ('Polygon', 'MultiLineString'):
        return [[transform(p) for p in line] for line in c]
    if kind == 'MultiPolygon':
        return [[[transform(p) for p in line] for line in poly] for poly in c]
    if kind == 'GeometryCollection':
        return None


def classify(layer, f, geom_type):
    p = f['properties']
    if layer == 'place' and geom_type == 1: return 'place'
    if layer == 'water' and geom_type == 3 and p.get('class') in ('river', 'lake'): return 'water'
    if layer == 'waterway' and geom_type == 2 and p.get('class') == 'river': return 'waterway'
    if layer == 'water_name': return 'water_name'
    if layer == 'mountain_peak': return 'mountain_peak'
    if layer == 'park' or p.get('class') == 'park' or p.get('leisure') == 'park': return 'park'
    return None


def main():
    from geo_utils import padded_tiles
    index = load_json(ROOT / 'ofm' / 'tiles.json')
    allcoords = padded_tiles(WORK, .5, 10)
    expected = {(z,x,y) for z,x,y in allcoords}
    cached = {(r['z'],r['x'],r['y']) for r in index.get('records', [])}
    if not index.get('complete') or not cached.issuperset(expected):
        raise RuntimeError('Cannot mark outputs complete: %d of %d required tiles cached' % (len(cached&expected),len(expected)))
    data = {k:[] for k in ['place','water','waterway','water_name','mountain_peak','park']}
    error_list = []
    count = 0
    for rec in index['records']:
        p = ROOT / rec['path']
        if not p.exists() or sha256(p.read_bytes()) != rec['body_sha256']:
            error_list.append({'tile': rec['path'], 'error': 'body hash mismatch'})
            continue
        raw = p.read_bytes()
        try:
            layers = mapbox_vector_tile.decode(raw)
            for layer, value in layers.items():
                extent = value['extent']
                for f in value['features']:
                    count += 1
                    ftype = f['geometry']['typeID'] if 'typeID' in f['geometry'] else f['geometry']['type']
                    typ = ftype if isinstance(ftype, int) else {'Point':1,'LineString':2,'Polygon':3,'MultiPoint':1,'MultiLineString':2,'MultiPolygon':3}[ftype]
                    target = classify(layer, f, typ)
                    if not target: continue
                    raw_geom = json.dumps(f['geometry'], ensure_ascii=True)
                    orig = json.loads(raw_geom)
                    tf = lambda c:project(c[0],c[1],rec['z'],rec['x'],rec['y'],extent)
                    geom = {'type':f['geometry']['type'], 'coordinates':coords(f['geometry'],tf)}
                    data[target].append({'element_id':f.get('id'), 'type':f['geometry']['type'],
                      'mvt_type':typ, 'props':f['properties'], 'geometry':geom, 'geometry_raw':orig,
                      'source_layer':layer, 'source_tile':'%s/%s/%s'%(rec['z'],rec['x'],rec['y']),
                      'source_z':rec['z'],'source_x':rec['x'],'source_y':rec['y'],
                      'extent':extent,'tile_body_sha256':rec['body_sha256']})
        except Exception as e:
            error_list.append({'tile':rec['path'],'error':repr(e)})
    outputs={}
    for name,features in data.items():
        filename='osm_'+name+'.json'
        write_json(ROOT/filename,{'zoom':10,'bbox':index['bbox'],'WGS84':True,
          'crs':'urn:ogc:def:crs:OGC:1.3:CRS84','complete':not error_list,'features':features})
        outputs[filename]={'features':len(features),'complete':not error_list,
          'sha256':sha256((ROOT/filename).read_bytes())}
    result={'complete':not error_list,'zoom':10,'source_features':count,'outputs':outputs,'errors':error_list,
      'covers_required_tiles':True,'retains_source_ids_and_all_tile_properties':True,
      'decoder':'mapbox-vector-tile 2.3.0 installed ./tools/vendor',
      'geometry_note':'WGS84 un-clipped per tile, includes buffer. MVT IDs local; no fabricated OSM ids; duplicate clipped fragments intentionally retained.'}
    write_json(ROOT/'ofm'/'extraction.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if error_list: raise RuntimeError('MVT completed with errors, status incomplete')

if __name__=='__main__':main()
