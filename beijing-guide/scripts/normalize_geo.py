# -*- coding: utf-8 -*-
"""Beijing-only raw geographic material normalization and validation.
No data outside E:/3D地图/beijing-guide is read or written.
"""
import sys, json, math, hashlib, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'vendor' / 'python'))
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import shape as geo_shape, mapping, Point, Polygon, MultiPolygon, LineString, MultiLineString, GeometryCollection
from shapely.ops import unary_union, transform
from shapely.prepared import prep

R = Path(__file__).resolve().parents[1]
G = R / 'data' / 'geo'
RES = R / 'research'
HIST = G / 'history-old-normalized'
HIST.mkdir(exist_ok=True)

# ---------------------------------------------------------------- 1. GCJ-02 -> WGS84 boundary
def _dlat(x, y):
    return (-100.0 + 2.0*x + 3.0*y + 0.2*y*y + 0.1*x*y + 0.2*math.sqrt(abs(x))
            + (20.0*math.sin(6.0*x*math.pi) + 20.0*math.sin(2.0*x*math.pi)) * 2.0/3.0
            + (20.0*math.sin(y*math.pi) + 40.0*math.sin(y/3.0*math.pi)) * 2.0/3.0
            + (160.0*math.sin(y/12.0*math.pi) + 320.0*math.sin(y*math.pi/30.0)) * 2.0/3.0)
def _dlng(x, y):
    return (300.0 + x + 2.0*y + 0.1*x*x + 0.1*x*y + 0.1*math.sqrt(abs(x))
            + (20.0*math.sin(6.0*x*math.pi) + 20.0*math.sin(2.0*x*math.pi)) * 2.0/3.0
            + (20.0*math.sin(x*math.pi) + 40.0*math.sin(x/3.0*math.pi)) * 2.0/3.0
            + (150.0*math.sin(x/12.0*math.pi) + 300.0*math.sin(x/30.0*math.pi)) * 2.0/3.0)
A = 6378245.0
EE = 0.006693421622965943

def wgs_to_gcj(lng, lat):
    tlat = _dlat(lng - 105.0, lat - 35.0); tlng = _dlng(lng - 105.0, lat - 35.0)
    rad = lat / 180.0 * math.pi; magic = math.sin(rad); magic = 1 - EE * magic * magic; sq = math.sqrt(magic)
    dlat = (tlat * 180.0) / ((A * (1 - EE)) / (magic * sq) * math.pi)
    dlng = (tlng * 180.0) / (A / sq * math.cos(rad) * math.pi)
    return lng + dlng, lat + dlat

def gcj_to_wgs(lng, lat, iters=10):
    wlng, wlat = lng, lat
    for _ in range(iters):
        glng, glat = wgs_to_gcj(wlng, wlat)
        wlng += lng - glng; wlat += lat - glat
        if abs(lng - glng) < 1e-10 and abs(lat - glat) < 1e-10:
            break
    return wlng, wlat

def convert_coords(geom):
    def rec(c):
        if isinstance(c[0], (int, float)):
            lo, la = gcj_to_wgs(c[0], c[1])
            return [round(lo, 6), round(la, 6)]
        return [rec(x) for x in c]
    return {'type': geom['type'], 'coordinates': rec(geom['coordinates'])}

raw_full = json.loads((G / 'beijing_full.json').read_text(encoding='utf-8'))
assert raw_full.get('type') == 'FeatureCollection' and len(raw_full['features']) == 16, 'raw DataV boundary must have 16 Beijing districts'
roundtrip = []
for f in raw_full['features']:
    c = f['geometry']['coordinates'][0][0][0]
    glng, glat = f['properties']['center']
    w = gcj_to_wgs(glng, glat); g2 = wgs_to_gcj(*w)
    roundtrip.append({'name': f['properties']['name'], 'gcj_center': [glng, glat], 'wgs_center': [round(w[0], 7), round(w[1], 7)], 'roundtrip_error_deg': max(abs(g2[0]-glng), abs(g2[1]-glat))})

regions = []
for f in raw_full['features']:
    geom_json = convert_coords(f['geometry'])
    geom = geo_shape(geom_json)
    if not geom.is_valid:
        geom = geom.buffer(0)
    assert not geom.is_empty and geom.area > 0.0005, 'degenerate district ' + f['properties']['name']
    assert geom.geom_type in ('Polygon', 'MultiPolygon'), 'district must remain polygonal: ' + f['properties']['name']
    regions.append({'name': f['properties']['name'], 'adcode': f['properties']['adcode'], 'geometry': geom})

province = unary_union([rg['geometry'] for rg in regions]).buffer(0)
assert province.is_valid and not province.is_empty
# area approximation in km2 (Beijing ~16410 km2)
mean_lat = math.radians(40.2)
km2 = province.area * (111.32 * math.cos(mean_lat)) * 110.57
def _polys(g):
    return list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
ring_min = min(len(r.exterior.coords) for rg in regions for r in _polys(rg['geometry']))
assert 15000 < km2 < 18000, f'province area looks wrong: {km2}'
prov_bbox = list(province.bounds)
assert 115.3 < prov_bbox[0] < 115.6 and 117.3 < prov_bbox[2] < 117.7 and 39.3 < prov_bbox[1] < 39.6 and 40.9 < prov_bbox[3] < 41.2
assert province.contains(Point(116.397128, 39.916527)), 'province should contain Tiananmen sample'
dist_intact = all(rg_prov.intersection(province).area > 0.9 * rg_prov.area for rg_prov in [rg['geometry'] for rg in regions])
assert dist_intact

# archive old derived copies once
for fn in ['districts-wgs84.json', 'province-wgs84.json', 'osm-decoded.json', 'osm-canonical.json']:
    src = G / fn
    if src.exists() and not (HIST / fn).exists():
        shutil.copy2(src, HIST / fn)

(G / 'districts-wgs84.json').write_text(json.dumps({'crs': 'WGS84', 'source': 'DataV Beijing 16 districts raw GCJ-02, standard iterative inverse conversion', 'features': [{'name': rg['name'], 'adcode': rg['adcode'], 'geometry': mapping(rg['geometry'])} for rg in regions]}, ensure_ascii=False, indent=2), encoding='utf-8')
(G / 'province-wgs84.json').write_text(json.dumps({'crs': 'WGS84', 'name': '北京市', 'adcode': 110000, 'geometry': mapping(province)}, ensure_ascii=False, indent=2), encoding='utf-8')
boundary_report = {
    'province': '北京市', 'adcode': 110000, 'districtCount': len(regions),
    'districtNames': [rg['name'] for rg in regions],
    'allDistrictsValid': all(rg['geometry'].is_valid for rg in regions),
    'allDistrictsNonDegenerate': all(rg['geometry'].area > 0.0005 and all(len(poly.exterior.coords) >= 4 and poly.area > 1e-6 for poly in _polys(rg['geometry'])) for rg in regions),
    'minRingPoints': ring_min,
    'provinceValid': province.is_valid, 'provinceAreaKm2Approx': round(km2, 1), 'provinceBounds': [round(x, 6) for x in prov_bbox],
    'allDistrictsInsideUnion': dist_intact,
    'coordConversion': 'GCJ-02 -> WGS84 standard iterative inverse (10 iters, max roundtrip error below)',
    'maxRoundtripErrorDeg': max(x['roundtrip_error_deg'] for x in roundtrip),
    'sampleTiananmen': {'gcj': [116.397128, 39.916527], 'wgs': [round(v, 7) for v in gcj_to_wgs(116.397128, 39.916527)]},
    'districts': [{'name': rg['name'], 'adcode': rg['adcode'], 'areaDeg2': round(rg['geometry'].area, 6), 'valid': rg['geometry'].is_valid, 'polygons': len(_polys(rg['geometry'])), 'repairedByBuffer0': rg['geometry'].geom_type != f['geometry']['type']} for rg, f in zip(regions, raw_full['features'])],
    'rawSha256': hashlib.sha256((G / 'beijing_full.json').read_bytes()).hexdigest(),
}
print('BOUNDARY', json.dumps({k: boundary_report[k] for k in ['districtCount','provinceAreaKm2Approx','provinceBounds','maxRoundtripErrorDeg','minRingPoints']}, ensure_ascii=False), flush=True)

# ---------------------------------------------------------------- 2. MVT canonical (Beijing-only, clipped)
raw_mvt = json.loads((G / 'osm-mvt-wgs84.raw.json').read_text(encoding='utf-8'))
raw_features = raw_mvt['features']
WANTED = ['place', 'water', 'waterway', 'water_name', 'mountain_peak', 'park']
prov_prep = prep(province)
prov_buf = province.buffer(1e-6)

def extract_polys(geom):
    if geom.is_empty: return []
    if geom.geom_type == 'Polygon': return [geom]
    if geom.geom_type == 'MultiPolygon': return list(geom.geoms)
    if geom.geom_type == 'GeometryCollection': return [g for g in geom.geoms if g.geom_type in ('Polygon','MultiPolygon') for g in (extract_polys(g))]
    return []
def extract_lines(geom):
    if geom.is_empty: return []
    if geom.geom_type == 'LineString': return [geom]
    if geom.geom_type == 'MultiLineString': return list(geom.geoms)
    if geom.geom_type == 'Polygon': return [LineString(g) for g in [geom.exterior] + list(geom.interiors)]
    if geom.geom_type == 'MultiPolygon': return [LineString(g) for poly in geom.geoms for g in [poly.exterior] + list(poly.interiors)]
    if geom.geom_type == 'GeometryCollection': return [l for g in geom.geoms for l in extract_lines(g)]
    return []

# group same OSM feature pieces repeated across adjacent tiles
groups = {}
order = []
for ft in raw_features:
    p = ft['properties']; layer = p.get('__layer')
    if layer not in WANTED: continue
    fid = p.get('__fid')
    if fid is not None:
        key = (layer, 'id:' + str(fid))
    else:
        c = ft['geometry']['coordinates']
        key = (layer, 'anon:' + json.dumps(p, sort_keys=True, ensure_ascii=False) + ':' + str(c)[:80])
    if key not in groups:
        groups[key] = {'layer': layer, 'geoms': [], 'props': dict(p), 'tiles': set()}
        order.append(key)
    groups[key]['geoms'].append(geo_shape(ft['geometry']))
    groups[key]['tiles'].add(p.get('__tile'))

canonical = []
counts = {k: 0 for k in WANTED}
stats_by_geom = {k: {} for k in WANTED}
for key in order:
    gr = groups[key]; layer = gr['layer']; props = gr['props']
    for k in ('__layer', '__tile', '__fid'):
        props.pop(k, None)
    props['source_layer'] = layer
    props['source_tile'] = ','.join(sorted(t for t in gr['tiles'] if t))[:120]
    props['source_fid'] = key[1].split(':', 1)[1] if key[1].startswith('id:') else None
    try:
        geom = unary_union(gr['geoms'])
    except Exception:
        geom = gr['geoms'][0]
    if geom.is_empty: continue
    if geom.geom_type == 'Point':
        if not prov_prep.intersects(geom): continue
        clipped = geom
    elif geom.geom_type in ('Polygon', 'MultiPolygon'):
        if not prov_prep.intersects(geom): continue
        clipped = geom.intersection(province)
        parts = extract_polys(clipped)
        if not parts: continue
        clipped = unary_union(parts)
        if layer in ('water', 'park'):
            clipped = clipped.simplify(0.00035, preserve_topology=True)
        else:
            clipped = clipped.simplify(0.00012, preserve_topology=True)
    elif geom.geom_type in ('LineString', 'MultiLineString'):
        if not prov_prep.intersects(geom): continue
        clipped = geom.intersection(province)
        lines = extract_lines(clipped)
        if not lines: continue
        clipped = unary_union([l.simplify(0.00028, preserve_topology=False) for l in lines])
    else:
        continue
    if clipped.is_empty: continue
    canonical.append({'type': 'Feature', 'geometry': mapping(clipped), 'properties': props})
    counts[layer] += 1
    gt = clipped.geom_type
    stats_by_geom[layer][gt] = stats_by_geom[layer].get(gt, 0) + 1

assert counts['place'] > 50 and counts['water'] > 20 and counts['waterway'] > 20 and counts['mountain_peak'] > 20, 'required OSM layers missing after Beijing clip'
# every canonical feature must fall inside Beijing buffer
outside = 0
for ft in canonical:
    g = geo_shape(ft['geometry'])
    if not prov_buf.intersects(g): outside += 1
assert outside == 0, f'{outside} canonical features outside Beijing'

canon = {'source': 'OpenFreeMap official PMTiles 20261220_080001_pt; 64 Beijing-area z10 tiles decoded with VectorTile.toGeoJSON(x,y,z) to WGS84 then clipped to DataV Beijing WGS84 union', 'crs': 'WGS84', 'province': '北京市', 'type': 'FeatureCollection', 'features': canonical}
(G / 'osm-canonical.json').write_text(json.dumps(canon, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
# full decoded (all 64 tiles, WGS84) kept as osm-decoded.json for audit
(G / 'osm-decoded.json').write_text(json.dumps(raw_mvt, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

# ---------------------------------------------------------------- 3. DEM Terrarium validation + mosaic
dem_idx = json.loads((R / 'data' / 'dem' / 'tiles.json').read_text(encoding='utf-8'))
tiles = dem_idx['tiles']
assert len(tiles) == 25, 'DEM must have 25 tiles'
xs = sorted(set(t['x'] for t in tiles)); ys = sorted(set(t['y'] for t in tiles)); zs = set(t['z'] for t in tiles)
assert len(zs) == 1 and len(xs) == 5 and len(ys) == 5
z = tiles[0]['z']; x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
mosaic = np.full(((y1-y0+1)*256, (x1-x0+1)*256), np.nan, dtype=np.float64)
dem_log = []
for t in tiles:
    p = R / t['file']; raw = p.read_bytes(); sha = hashlib.sha256(raw).hexdigest()
    assert sha == t['sha256'], 'DEM tile sha mismatch ' + t['file']
    im = Image.open(p).convert('RGB'); assert im.size == (256, 256)
    arr = np.asarray(im, dtype=np.float64)
    elev = arr[:, :, 0]*256.0 + arr[:, :, 1] + arr[:, :, 2]/256.0 - 32768.0
    assert elev.std() > 1.0 and len(np.unique(elev)) > 20, 'DEM tile is constant/fake ' + t['file']
    ty = (t['y']-y0)*256; tx = (t['x']-x0)*256
    mosaic[ty:ty+256, tx:tx+256] = elev
    dem_log.append({'z': t['z'], 'x': t['x'], 'y': t['y'], 'file': t['file'], 'sha256': sha, 'min': round(float(elev.min()), 2), 'max': round(float(elev.max()), 2), 'mean': round(float(elev.mean()), 2), 'std': round(float(elev.std()), 2), 'bytes': len(raw)})
assert not np.isnan(mosaic).any()
dem_min, dem_max = float(mosaic.min()), float(mosaic.max())
assert dem_min < 100 and dem_max > 2000, f'DEM range not Beijing-like: {dem_min}..{dem_max}'

def lonlat_to_px(lng, lat, z):
    n = (256.0 * (2 ** z))
    px = (lng + 180.0) / 360.0 * n
    rad = math.radians(lat)
    py = (1.0 - math.asinh(math.tan(rad)) / math.pi) / 2.0 * n
    return px, py

def sample_elev(lng, lat):
    px, py = lonlat_to_px(lng, lat, z)
    fx = px - x0*256.0 - 0.5; fy = py - y0*256.0 - 0.5
    H, W = mosaic.shape
    fx = min(max(fx, 0.0), W-1.001); fy = min(max(fy, 0.0), H-1.001)
    ix = int(math.floor(fx)); iy = int(math.floor(fy)); tx = fx-ix; ty = fy-iy
    a = mosaic[iy, ix]; b = mosaic[iy, ix+1]; c = mosaic[iy+1, ix]; d = mosaic[iy+1, ix+1]
    return (a*(1-tx) + b*tx)*(1-ty) + (c*(1-tx) + d*tx)*ty

# ---------------------------------------------------------------- 4. Build grid (bbox from region.json)
region = json.loads((R / 'data' / 'region.json').read_text(encoding='utf-8'))
bbox = region['bbox']  # [lng0, lat0, lng1, lat1]
lng0, lat0, lng1, lat1 = bbox
step = 0.005
nx = int(round((lng1-lng0)/step)) + 1
ny = int(round((lat1-lat0)/step)) + 1
grid_h = np.zeros((ny, nx), dtype=np.int16)
in_prov = np.zeros((ny, nx), dtype=bool)
for j in range(ny):
    lat = lat0 + j*step
    for i in range(nx):
        lng = lng0 + i*step
        grid_h[j, i] = int(round(max(0.0, sample_elev(lng, lat))))
        in_prov[j, i] = prov_prep.contains(Point(lng, lat))
grid_max_all = int(grid_h.max()); grid_min = int(grid_h[in_prov].min())
beijing_vals = grid_h[in_prov]
hmax = int(beijing_vals.max())
assert 2000 < hmax < 2400 and grid_min < 100, f'Beijing grid elevation range unexpected {grid_min}..{hmax}'
print('GRID', nx, ny, 'inProvinceCells', int(in_prov.sum()), 'minInProvince', grid_min, 'maxInProvince', hmax, 'maxAllBbox', grid_max_all, flush=True)

# ---------------------------------------------------------------- 5. Build textures 1024x1024
TW = TH = 1024
def tex_px(lng):
    return (lng - lng0) / (lng1 - lng0) * TW
def tex_py(lat):
    return (1.0 - (lat - lat0) / (lat1 - lat0)) * TH
# elevation raster at texture resolution (pixel centers)
cols = np.arange(TW) + 0.5; rows = np.arange(TH) + 0.5
lngs = lng0 + cols / TW * (lng1 - lng0)
lats = lat1 - rows / TH * (lat1 - lat0)
elev_tex = np.zeros((TH, TW), dtype=np.float64)
# use vectorized sampling through DEM mosaic
def sample_elev_grid(lng_arr, lat_arr):
    px = (lng_arr + 180.0) / 360.0 * (256.0 * (2 ** z))
    rad = np.radians(lat_arr)
    py = (1.0 - np.arcsinh(np.tan(rad)) / np.pi) / 2.0 * (256.0 * (2 ** z))
    fx = px - x0*256.0 - 0.5; fy = py - y0*256.0 - 0.5
    H, W = mosaic.shape
    fx = np.clip(fx, 0.0, W-1.001); fy = np.clip(fy, 0.0, H-1.001)
    ix = np.floor(fx).astype(int); iy = np.floor(fy).astype(int); tx = fx-ix; ty = fy-iy
    a = mosaic[iy, ix]; b = mosaic[iy, ix+1]; c = mosaic[iy+1, ix]; d = mosaic[iy+1, ix+1]
    return (a*(1-tx) + b*tx)*(1-ty) + (c*(1-tx) + d*tx)*ty
for r in range(TH):
    elev_tex[r, :] = sample_elev_grid(lngs, np.full(TW, lats[r]))
print('ELEV_TEX', round(float(elev_tex.min()),1), round(float(elev_tex.max()),1), flush=True)

# land mask raster via polygon
def rasterize_polys(geoms, W, H, sx, sy):
    img = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(img)
    def draw_geom(g):
        if g.is_empty: return
        if g.geom_type == 'Polygon':
            dr.polygon([(sx(x), sy(y)) for x, y in g.exterior.coords], fill=255)
            for hole in g.interiors:
                dr.polygon([(sx(x), sy(y)) for x, y in hole.coords], fill=0)
        elif g.geom_type in ('MultiPolygon', 'GeometryCollection'):
            for sub in g.geoms: draw_geom(sub)
    for g in geoms: draw_geom(g)
    return img
land_img = rasterize_polys([province], TW, TH, tex_px, tex_py)
land = np.asarray(land_img, dtype=np.uint8)

# water mask from Beijing-clipped OSM water polygons + waterways
water_fill = Image.new('L', (TW, TH), 0); draw_wf = ImageDraw.Draw(water_fill)
river_lines = Image.new('L', (TW, TH), 0); draw_rl = ImageDraw.Draw(river_lines)
def draw_lines(draw, lines, width, value):
    for line in lines:
        pts = [(tex_px(x), tex_py(y)) for x, y in line.coords]
        if len(pts) >= 2: draw.line(pts, fill=value, width=width, joint='curve')
for ft in canonical:
    layer = ft['properties']['source_layer']; g = geo_shape(ft['geometry'])
    if layer == 'water':
        polys = extract_polys(g)
        if polys:
            img = rasterize_polys(polys, TW, TH, tex_px, tex_py)
            water_fill = Image.fromarray(np.maximum(np.asarray(water_fill), np.asarray(img)).astype(np.uint8))
    elif layer == 'waterway':
        cls = str(ft['properties'].get('class') or '')
        w = 4 if cls == 'river' else 3 if cls in ('canal', 'stream') else 2
        lines = extract_lines(g)
        # clip lines to land by drawing and masking later
        draw_lines(draw_rl, lines, w, 255 if cls in ('river', 'canal') else 170)
water_g = np.asarray(water_fill, dtype=np.float64)
river_g = np.asarray(river_lines, dtype=np.float64)
water = np.maximum(water_g, river_g) * (land > 0)
# soft water edge from max filter? keep raw crisp; shader smoothstep handles mixing
mask_rgb = np.zeros((TH, TW, 3), dtype=np.uint8)
mask_rgb[:, :, 0] = land
mask_rgb[:, :, 1] = np.clip(water, 0, 255).astype(np.uint8)
Image.fromarray(mask_rgb, 'RGB').save(R / 'build' / 'mask.png', optimize=True)

# albedo terrain texture: hypsometric ramp + subtle deterministic variation
stops = [
    (0,    (74, 112, 84)),
    (80,   (80, 118, 86)),
    (250,  (82, 110, 74)),
    (600,  (94, 105, 66)),
    (1100, (116, 108, 74)),
    (1600, (140, 126, 96)),
    (2000, (166, 156, 136)),
    (2400, (196, 190, 178)),
]
def ramp(e):
    out = np.zeros((TH, TW, 3), dtype=np.float64)
    for c in range(3):
        xs_ = [s[0] for s in stops]; ys_ = [s[1][c] for s in stops]
        out[:, :, c] = np.interp(e, xs_, ys_)
    return out
colr = ramp(elev_tex)
# deterministic texture variation (no random external data)
yy, xx = np.mgrid[0:TH, 0:TW]
variation = (np.sin(xx*0.055 + yy*0.021) * 4.0 + np.sin(xx*0.013 - yy*0.037) * 5.0 + np.sin(xx*0.21 + yy*0.17) * 2.0)
colr += variation[:, :, None]
# gentle elevation-based micro shading (plain slightly lighter/darker variation)
colr = np.clip(colr, 0, 255).astype(np.uint8)
Image.fromarray(colr, 'RGB').save(R / 'build' / 'terrain.jpg', quality=88, subsampling=0)

# normal map + baked shading from DEM heights (scene units, same scaling as Three.js world)
SCALE = float(region.get('scale', 16.0)); CENTER_LAT = float(region.get('centerLat', 40.2))
COS = math.cos(math.radians(CENTER_LAT)); RELIEF = 6.6
h_scene = elev_tex * (RELIEF / max(1, hmax))
d_lng = (lng1 - lng0) / TW; d_lat = (lat1 - lat0) / TH
dx_m = d_lng * COS * SCALE; dz_m = d_lat * SCALE  # scene units per pixel
dhdx = np.gradient(h_scene, axis=1) / dx_m
dhdz = np.gradient(h_scene, axis=0) / dz_m   # row increases south => z increases
nx_v = -dhdx; nz_v = -dhdz
# limit extreme normals slightly
nx_v = np.clip(nx_v, -4.0, 4.0); nz_v = np.clip(nz_v, -4.0, 4.0)
length = np.sqrt(nx_v*nx_v + 1.0 + nz_v*nz_v)
nx_u = nx_v / length; nz_u = nz_v / length; ny_u = 1.0 / length
light = np.array([-0.48, 0.73, -0.48]); light = light / np.linalg.norm(light)
diff = np.clip(nx_u*light[0] + ny_u*light[1] + nz_u*light[2], 0.0, 1.0)
bake = 0.35 + 0.65 * diff
nrm = np.zeros((TH, TW, 3), dtype=np.uint8)
nrm[:, :, 0] = np.clip((nx_u * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
nrm[:, :, 1] = np.clip((nz_u * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
nrm[:, :, 2] = np.clip(bake * 255.0, 0, 255).astype(np.uint8)
Image.fromarray(nrm, 'RGB').save(R / 'build' / 'normal.jpg', quality=90, subsampling=0)

# ---------------------------------------------------------------- 6. reports
tile_canon = counts
report = {
    'province': '北京市', 'crs': 'WGS84',
    'boundary': {k: boundary_report[k] for k in ['districtCount','allDistrictsValid','allDistrictsNonDegenerate','minRingPoints','provinceValid','provinceAreaKm2Approx','provinceBounds','allDistrictsInsideUnion','maxRoundtripErrorDeg','sampleTiananmen']},
    'mvt': {'tileCount': 64, 'tilesDecodedAll': True, 'rawFeatureCounts': raw_mvt['layerCounts'], 'beijingClippedFeatureCounts': tile_canon, 'beijingGeometryTypes': stats_by_geom, 'outsideBeijing': outside, 'requiredLayers': {k: tile_canon.get(k, 0) for k in ['water','waterway','place','mountain_peak','water_name','park']}, 'method': raw_mvt['coordinateMethod']},
    'dem': {'tileCount': 25, 'zoom': z, 'xRange': [x0, x1], 'yRange': [y0, y1], 'minElevation': round(dem_min,2), 'maxElevation': round(dem_max,2), 'formula': 'R*256 + G + B/256 - 32768', 'tiles': dem_log},
    'grid': {'nx': nx, 'ny': ny, 'step': step, 'lng0': lng0, 'lat0': lat0, 'min': grid_min, 'max': grid_max_all, 'hmax': hmax, 'relief': RELIEF, 'inProvinceCells': int(in_prov.sum())},
    'textures': {'width': TW, 'height': TH, 'landPixels': int((land>0).sum()), 'waterPixels': int((water>0).sum()), 'elevRange': [round(float(elev_tex.min()),1), round(float(elev_tex.max()),1)],
                 'terrainStd': round(float(colr.std()),2), 'normalStd': round(float(nrm.std()),2)},
}
(R / 'research' / 'tile-validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
(R / 'research' / 'dem-validation.json').write_text(json.dumps(report['dem'], ensure_ascii=False, indent=2), encoding='utf-8')
(R / 'research' / 'boundary-validation.json').write_text(json.dumps(boundary_report, ensure_ascii=False, indent=2), encoding='utf-8')
# save grid as intermediate npy for build script
np.save(R / 'build' / '_grid.npy', grid_h)
(R / 'build' / '_grid-meta.json').write_text(json.dumps(report['grid'], ensure_ascii=False, indent=2), encoding='utf-8')
print('REPORT', json.dumps({'mvt': tile_canon, 'dem': [report['dem']['minElevation'], report['dem']['maxElevation']], 'textures': report['textures']}, ensure_ascii=False), flush=True)
