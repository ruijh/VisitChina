# -*- coding: utf-8 -*-
import hashlib, io, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, 'photos', 'candidates')
UA = 'FujianTravelMapBot/1.0 (independent offline educational 3D map) python-urllib'
HD = {'User-Agent': UA}
def clean_name(s): return re.sub(r'[^A-Za-z0-9_.-]', '_', s)[:60]
def fetch(url, tries=2):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HD), timeout=35) as r: return r.status, r.headers.get('Content-Type', ''), r.read()
        except Exception as e: last = e; time.sleep(2)
    raise last
meta = json.load(open(os.path.join(CAND, 'candidates.json'), encoding='utf-8'))
dl_path = os.path.join(CAND, 'downloads.json'); downloads = json.load(open(dl_path, encoding='utf-8'))
picks = json.load(open(os.path.join(ROOT, 'photos', 'picks.json'), encoding='utf-8'))
try: FONT = lambda sz: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', sz)
except OSError: FONT = lambda sz: ImageFont.load_default()
for sid, idxs in picks.items():
    block = downloads.setdefault(sid, {'id': sid, 'name': sid, 'items': []})
    cands = meta[sid]['candidates']; d = os.path.join(CAND, sid); os.makedirs(d, exist_ok=True)
    for idx in idxs:
        c = cands[idx]
        if any(it.get('candIndex') == idx and it.get('status') == 'ok' for it in block['items']):
            print('have', sid, idx, flush=True); continue
        url = c.get('thumburl') or c.get('url')
        fn = f'p{idx:02d}_' + clean_name(os.path.basename(c['title'].replace('File:', '')))[:50]
        if not fn.lower().endswith('.jpg'): fn += '.jpg'
        fp = os.path.join(d, fn)
        try:
            if not os.path.exists(fp) or os.path.getsize(fp) < 5000:
                code, ct, raw = fetch(url)
                if 'image/jpeg' not in ct and raw[:3] != b'\xff\xd8\xff': raise ValueError('not jpeg: ' + ct)
                open(fp, 'wb').write(raw); time.sleep(0.4)
            raw = open(fp, 'rb').read()
            with Image.open(io.BytesIO(raw)) as im:
                if im.format != 'JPEG': raise ValueError('decode not JPEG')
                iw, ih = im.size; im.verify()
            if iw < 800 or ih < 500: raise ValueError(f'too small {iw}x{ih}')
            block['items'].append({'candIndex': idx, 'file': os.path.relpath(fp, ROOT).replace('\\', '/'), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'w': iw, 'h': ih, 'sourceUrl': url, 'originalUrl': c.get('url'), 'page': c.get('page'), 'title': c['title'], 'artist': c['artist'], 'artistRaw': c['artistRaw'], 'license': c['license'], 'licenseUrl': c.get('licenseUrl'), 'thumburl': c.get('thumburl'), 'origW': c.get('w'), 'origH': c.get('h'), 'description': c.get('description'), 'date': c.get('date'), 'downloadedAt': datetime.now(timezone.utc).isoformat(), 'status': 'ok'})
            print('  ok', sid, idx, iw, ih, c['title'][5:55], flush=True)
        except Exception as e:
            print('  FAIL', sid, idx, repr(e), flush=True)
    json.dump(downloads, open(dl_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    items = [it for it in block['items'] if it.get('status') == 'ok' and it['candIndex'] in idxs]
    CW, CH = 520, 360; cols = 2; rows = max(1, (len(items) + 1) // 2)
    sheet = Image.new('RGB', (cols * CW, rows * (CH + 26)), (18, 24, 32)); dr = ImageDraw.Draw(sheet); f = FONT(18)
    for n, it in enumerate(items):
        im = Image.open(os.path.join(ROOT, it['file'])).convert('RGB'); im.thumbnail((CW - 8, CH - 4), Image.LANCZOS)
        x = (n % cols) * CW + (CW - im.width) // 2; y = (n // cols) * (CH + 26) + 2; sheet.paste(im, (x, y))
        dr.text(((n % cols) * CW + 8, (n // cols) * (CH + 26) + CH + 1), f"[{it['candIndex']}] {it['w']}x{it['h']}", fill=(255, 220, 120), font=f)
    out = os.path.join(CAND, 'sheets', sid + '_pick.jpg'); sheet.save(out, quality=86); print('pick sheet', sid, len(items), sheet.size, flush=True)
print('PICK DONE')