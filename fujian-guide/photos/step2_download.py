# -*- coding: utf-8 -*-
import hashlib, io, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, 'photos', 'candidates')
UA = 'FujianTravelMapBot/1.0 (independent offline educational 3D map) python-urllib'
HD = {'User-Agent': UA}
def clean_name(s): return re.sub(r'[^A-Za-z0-9_.-]', '_', s)[:60]
def fetch(url, tries=4):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HD), timeout=90) as r:
                return r.status, r.headers.get('Content-Type', ''), r.read()
        except Exception as e:
            last = e; time.sleep(3 + i * 3)
    raise last
meta = json.load(open(os.path.join(CAND, 'candidates.json'), encoding='utf-8'))
dl_path = os.path.join(CAND, 'downloads.json')
downloads = json.load(open(dl_path, encoding='utf-8')) if os.path.exists(dl_path) else {}
only = sys.argv[1] if len(sys.argv) > 1 else None
for sid, block in meta.items():
    if only and sid != only: continue
    if sid in downloads and downloads[sid].get('items'):
        print('skip', sid, len(downloads[sid]['items']), flush=True); continue
    cands = block.get('candidates', [])
    picked = []
    for i, c in enumerate(cands):
        if not c.get('mime') == 'image/jpeg': continue
        w, h = c.get('w') or 0, c.get('h') or 0
        if w < 1200 or h < 700: continue
        ar = w / h if h else 0
        if ar < 1.15 or ar > 2.15: continue
        lic = (c.get('license') or '').lower()
        if not lic or 'fair' in lic or 'non-free' in lic: continue
        picked.append((i, c))
        if len(picked) >= 8: break
    d = os.path.join(CAND, sid); os.makedirs(d, exist_ok=True)
    items = []
    for idx, c in picked:
        url = c.get('thumburl') or c.get('url')
        fn = f'{idx:02d}_{clean_name(os.path.basename(c["title"].replace("File:", "")))}.jpg'
        if not fn.lower().endswith('.jpg'): fn += '.jpg'
        fp = os.path.join(d, fn)
        try:
            if not os.path.exists(fp) or os.path.getsize(fp) < 5000:
                code, ct, raw = fetch(url)
                if 'image/jpeg' not in ct and not raw[:3] == b'\xff\xd8\xff': raise ValueError('not jpeg: ' + ct)
                open(fp, 'wb').write(raw); time.sleep(0.4)
            raw = open(fp, 'rb').read()
            with Image.open(io.BytesIO(raw)) as im:
                if im.format != 'JPEG': raise ValueError('decode not JPEG')
                iw, ih = im.size; im.verify()
            if iw < 800 or ih < 500: raise ValueError(f'too small {iw}x{ih}')
            items.append({'candIndex': idx, 'file': os.path.relpath(fp, ROOT).replace('\\', '/'), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'w': iw, 'h': ih, 'sourceUrl': url, 'originalUrl': c.get('url'), 'page': c.get('page'), 'title': c['title'], 'artist': c['artist'], 'artistRaw': c['artistRaw'], 'license': c['license'], 'licenseUrl': c.get('licenseUrl'), 'thumburl': c.get('thumburl'), 'origW': c.get('w'), 'origH': c.get('h'), 'description': c.get('description'), 'date': c.get('date'), 'downloadedAt': datetime.now(timezone.utc).isoformat(), 'status': 'ok'})
            print('  ok', sid, idx, iw, ih, fn[:50], flush=True)
        except Exception as e:
            items.append({'candIndex': idx, 'file': os.path.relpath(fp, ROOT).replace('\\', '/'), 'title': c['title'], 'error': str(e), 'status': 'failed'})
            print('  FAIL', sid, idx, repr(e), flush=True)
    downloads[sid] = {'id': sid, 'name': block.get('name'), 'items': items}
    json.dump(downloads, open(dl_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('saved', sid, len(items), 'items', sum(1 for x in items if x['status'] == 'ok'), 'ok', flush=True)
print('DOWNLOAD STEP DONE', flush=True)