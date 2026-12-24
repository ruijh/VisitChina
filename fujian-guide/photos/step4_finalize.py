# -*- coding: utf-8 -*-
import hashlib, io, json, os, shutil, sys
from datetime import datetime, timezone
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, 'photos', 'candidates')
FINAL = os.path.join(ROOT, 'photos', 'final'); os.makedirs(FINAL, exist_ok=True)
sel = json.load(open(os.path.join(ROOT, 'photos', 'selection.json'), encoding='utf-8'))
dl = json.load(open(os.path.join(CAND, 'downloads.json'), encoding='utf-8'))
cands = json.load(open(os.path.join(CAND, 'candidates.json'), encoding='utf-8'))
def open_license(lic):
    l = (lic or '').strip(); ll = l.lower()
    if not l: return False
    if any(k in ll for k in ['fair', 'non-free', 'nonfree', 'all rights', 'copyright', '©']): return False
    return ll.startswith('cc') or 'public domain' in ll or 'cc0' in ll or 'pd' in ll
selected = {}; manifest = []
for sid, s in sel.items():
    src_block = dl.get(s['from'], {}); items = [it for it in src_block.get('items', []) if it.get('status') == 'ok' and it.get('candIndex') == s['idx']]
    if not items: sys.exit('missing downloaded item ' + sid)
    it = items[0]; src = os.path.join(ROOT, it['file'])
    raw = open(src, 'rb').read()
    with Image.open(io.BytesIO(raw)) as im:
        if im.format != 'JPEG': sys.exit('not jpeg ' + sid)
        w, h = im.size; im.verify()
    if w < 400 or h < 400: sys.exit('too small ' + sid)
    dst = os.path.join(FINAL, sid + '.jpg'); shutil.copyfile(src, dst)
    sha = hashlib.sha256(raw).hexdigest()
    # canonical metadata from candidates.json (authoritative, raw HTML kept separately)
    cand = None
    for c in cands.get(s['from'], {}).get('candidates', []):
        if c.get('title') == it.get('title'): cand = c; break
    lic = (cand.get('license') if cand else None) or it.get('license') or ''
    lic_url = (cand.get('licenseUrl') if cand else '') or ''
    artist = (cand.get('artist') if cand else None) or it.get('artist') or ''
    artist_raw = (cand.get('artistRaw') if cand else None) or it.get('artistRaw') or ''
    page = (cand.get('page') if cand else None) or it.get('page') or ''
    confirmed = open_license(lic)
    warn = '' if confirmed else '授权：未确认开放许可 / 公开再利用前须获得权利人许可'
    note = '视觉核验：' + s['vis']
    if not confirmed: note += '｜授权未确认开放许可，公开再利用前须获得权利人许可。'
    selected[sid] = {
        'id': sid, 'title': s['cap'], 'file': 'photos/final/' + sid + '.jpg',
        'artist': artist, 'artistRaw': artist_raw, 'page': page,
        'license': lic, 'licenseUrl': lic_url, 'licenseWarning': warn, 'usageConfirmed': confirmed,
        'desc': (cand.get('description') if cand else '') or '', 'note': note, 'checked': True,
        'checkedScope': '视觉/地点/元数据核验（mcode-tools describe_images 看图）；不等于商业或公开分发授权',
        'vision': s['vis'], 'sourceTitle': it.get('title'), 'sourceUrl': it.get('sourceUrl'), 'originalUrl': it.get('originalUrl'),
        'candidateFile': it['file'], 'sha256': sha, 'bytes': len(raw), 'w': w, 'h': h,
        'downloadedAt': it.get('downloadedAt'), 'verifiedAt': datetime.now(timezone.utc).isoformat(), 'image': f'{w}x{h}'
    }
    manifest.append({'id': sid, 'file': 'photos/final/' + sid + '.jpg', 'sha256': sha, 'bytes': len(raw), 'w': w, 'h': h, 'license': lic, 'artist': artist, 'page': page, 'usageConfirmed': confirmed})
    print(sid, w, h, lic, '|', artist[:24], '|', it['title'][5:56], flush=True)
json.dump(selected, open(os.path.join(ROOT, 'photos', 'selected.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'generatedAt': datetime.now(timezone.utc).isoformat(), 'count': len(manifest), 'items': manifest}, open(os.path.join(ROOT, 'photos', 'final-manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('FINALIZED', len(selected), 'unconfirmed:', [k for k, v in selected.items() if not v['usageConfirmed']])