"""Get z9 Mapzen terrarium around Sichuan, preserving all decoded outliers."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from PIL import Image
from geo_utils import ROOT, WORK, padded_tiles, session, sha256, write_json, bbox_dict


def stats(raw):
    with Image.open(BytesIO(raw)) as im:
        im.load()
        assert im.size == (256, 256)
        vals = [r * 256 + g + b / 256.0 - 32768.0 for r, g, b in im.convert('RGB').getdata()]
    return {'min_elevation_m': min(vals), 'max_elevation_m': max(vals),
            'unique_decoded_values': len(set(vals)), 'pixel_count': len(vals)}


def fetch(c):
    z, x, y = c
    p = ROOT / 'terrain' / str(z) / str(x) / (str(y) + '.png')
    url = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png' % c
    if p.exists() and p.stat().st_size:
        raw = p.read_bytes()
        return {'z': z, 'x': x, 'y': y, 'path': p.relative_to(ROOT).as_posix(),
                'bytes': len(raw), 'sha256': sha256(raw),
                'cached_verified': True, 'url': url, **stats(raw)}
    r = session().get(url, timeout=90)
    r.raise_for_status()
    raw = r.content
    assert r.headers.get('content-type', '').startswith('image/')
    info = stats(raw)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
    return {'z': z, 'x': x, 'y': y, 'path': p.relative_to(ROOT).as_posix(),
            'bytes': len(raw), 'sha256': sha256(raw), 'url': url,
            'imagery_sources': r.headers.get('x-amz-meta-x-imagery-sources'),
            'response_headers': dict(r.headers), **info}


def main():
    coords = padded_tiles(WORK, 0.45, 9)
    records = {}
    cp = ROOT / 'research' / 'terrain-records.json'
    for pos in range(0, len(coords), 8):
        with ThreadPoolExecutor(max_workers=3) as pool:
            fs = {pool.submit(fetch, c): c for c in coords[pos:pos + 8]}
            for f in as_completed(fs):
                c = fs[f]
                try:
                    rec = f.result()
                    records[c] = rec
                    print('terrain', len(records), '/', len(coords), flush=True)
                except Exception as e:
                    print('terrain ERROR', c, repr(e), flush=True)
                write_json(cp, {'complete': len(records) == len(coords),
                    'tile_count': len(coords), 'records': list(records.values())})
    good = [records[c] for c in coords if c in records]
    write_json(ROOT / 'terrain' / 'tiles.json', {
        'zoom': 9, 'scheme': 'xyz', 'bbox': bbox_dict((96.8, 25.3, 109.3, 35.1)),
        'work_bbox': bbox_dict(WORK), 'padding_degrees': 0.45,
        'tile_count': len(coords), 'verified_count': len(good),
        'complete': len(good) == len(coords),
        'decode_formula': 'R*256+G+B/256-32768',
        'attribution': 'Mapzen; SRTM data courtesy of the U.S. Geological Survey. Exact per-tile imagery headers.',
        'license_url': 'https://github.com/tilezen/joerd/blob/master/docs/attribution.md',
        'source_precision': 'Chinese z9 land by per-tile SRTM: nominal 30m, 90m nominal quality. It is NOT a 9m resolution claim. Output grid about 305.7m/pixel at equator.',
        'crs': 'Terrarium pixels in EPSG:3857; tile locations use WGS84 lon/lat conversion.',
        'tiles': [r['path'] for r in good], 'records': good})
    if len(good) != len(coords):
        raise RuntimeError('Incomplete terrain: %d/%d' % (len(good), len(coords)))

if __name__ == '__main__':
    main()
