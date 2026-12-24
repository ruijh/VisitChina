# -*- coding: utf-8 -*-
"""Download chosen Wikimedia Commons photos (+ alternates), verify decode, build web JPEG (<=1280px), record full provenance."""
import os, sys, json, time, hashlib, datetime, re, io, requests
from PIL import Image, ImageOps
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PH = os.path.join(ROOT, 'photos'); CAND = os.path.join(PH, 'candidates'); THUMBS = os.path.join(CAND, 'thumbs'); os.makedirs(THUMBS, exist_ok=True)
TARGETED = os.path.join(ROOT, 'data', 'research', 'targeted')
MANIFEST = os.path.join(PH, 'manifest.json'); NOW = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
S = requests.Session(); S.headers.update({'User-Agent': 'henan-guide-research/1.0 (independent photo audit; low frequency research)'})
OPEN_OK = re.compile(r'^(CC0|Public domain|CC BY(-SA)? \d\.\d|PD)', re.I)
def sha256_bytes(b): return hashlib.sha256(b).hexdigest()

def collect_meta(sid):
    idx = {}
    def add(arr):
        for r in arr or []:
            if r.get('title') and r['title'] not in idx: idx[r['title']] = r
    p = os.path.join(CAND, sid + '.json')
    if os.path.exists(p): add(json.load(open(p, encoding='utf-8')).get('candidates'))
    p = os.path.join(TARGETED, sid + '.json')
    if os.path.exists(p): add(json.load(open(p, encoding='utf-8')).get('candidates'))
    p = os.path.join(ROOT, 'data', 'research', 'commons-discovery.json')
    if os.path.exists(p):
        d = json.load(open(p, encoding='utf-8'))
        if sid in d: add(d[sid].get('top'))
    return idx

def download(url, dest, tries=4, min_bytes=4000, fast=False):
    if not url: return {'ok': False, 'error': 'no url'}
    last = ''
    for i in range(1, tries + 1):
        try:
            r = S.get(url, timeout=60)
            ct = r.headers.get('content-type', ''); b = r.content
            if r.status_code == 429:
                last = 'HTTP 429 (rate limited)'; ra = r.headers.get('Retry-After')
                if fast: return {'ok': False, 'error': 'HTTP 429 (rate limited; original host)', 'url': url, 'attempts': i}
                wait = min(90.0, max(20.0, float(ra) if ra and ra.replace('.','',1).isdigit() else 30.0 * i)); time.sleep(wait); continue
            if r.status_code != 200: last = 'HTTP %s' % r.status_code; time.sleep(3.0 * i); continue
            if 'image' not in ct.lower() or len(b) < min_bytes or b[:2] != b'\xff\xd8': last = 'unexpected content ct=%s bytes=%d magic=%r' % (ct, len(b), b[:4]); time.sleep(3.0 * i); continue
            os.makedirs(os.path.dirname(dest), exist_ok=True); open(dest, 'wb').write(b)
            return {'ok': True, 'httpStatus': 200, 'contentType': ct, 'bytes': len(b), 'sha256': sha256_bytes(b), 'downloadedAt': NOW(), 'attempts': i, 'url': url}
        except Exception as e:
            last = '%s: %s' % (type(e).__name__, str(e)[:90]); time.sleep(3.0 * i)
    return {'ok': False, 'error': last, 'url': url, 'attempts': tries}

def process_image(src_path, web_path, max_w=1280, quality=82):
    im = Image.open(src_path); im.load()
    src_fmt = im.format; src_size = im.size
    im2 = ImageOps.exif_transpose(im).convert('RGB')
    if im2.width > max_w:
        h = round(im2.height * max_w / im2.width); im2 = im2.resize((max_w, h), Image.LANCZOS)
    os.makedirs(os.path.dirname(web_path), exist_ok=True)
    im2.save(web_path, 'JPEG', quality=quality, optimize=True, progressive=True)
    chk = Image.open(web_path); chk.load()
    b = open(web_path, 'rb').read()
    return {'sourceFormat': src_fmt, 'sourceWidth': src_size[0], 'sourceHeight': src_size[1], 'webWidth': chk.size[0], 'webHeight': chk.size[1], 'webBytes': len(b), 'webSha256': sha256_bytes(b), 'webFormat': chk.format, 'decodeOk': chk.size[0] >= 400}

def lic_status(lic):
    lic = lic or ''
    if OPEN_OK.search(lic.strip()): return 'commons-listed-open-license'
    if not lic: return 'unconfirmed-no-license-metadata'
    return 'unconfirmed-check-license'

def main():
    sel = json.load(open(os.path.join(PH, 'selections.json'), encoding='utf-8'))
    manifest = json.load(open(MANIFEST, encoding='utf-8')) if os.path.exists(MANIFEST) else {'generatedAt': NOW(), 'note': 'checked=true records visual/place/metadata verification only; it is NOT a distribution license clearance. Wikimedia Commons metadata is user-contributed; re-users must verify license and attribution terms on the source page.', 'stations': {}}
    only = sys.argv[1:] or None
    for sid, s in sel['stations'].items():
        if only and sid not in only: continue
        prev = manifest['stations'].get(sid)
        if prev and not os.environ.get('FORCE') and prev.get('chosen', {}).get('webFile') and prev.get('chosen', {}).get('title') == s['chosen']:
            continue
        idx = collect_meta(sid)
        title = s['chosen']
        rec = idx.get(title)
        if not rec:
            print('META MISSING for', sid, title.encode('unicode_escape')); manifest['stations'][sid] = {'stationId': sid, 'error': 'metadata not found for chosen title', 'candidatesRecord': 'photos/candidates/%s.json' % sid}; json.dump(manifest, open(MANIFEST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); continue
        d = os.path.join(PH, sid); os.makedirs(d, exist_ok=True)
        # 1) source rendition (1920px thumb is reliable; original host may be rate limited)
        captured = []
        src_dest = os.path.join(d, 'source_1920.jpg'); src_dl = None
        if rec.get('thumburl'):
            src_dl = download(rec['thumburl'], src_dest); captured.append({'kind': 'thumb-1920', **src_dl})
        # 2) attempt original (kept only if success)
        orig_dest = os.path.join(d, 'original.jpg'); orig_dl = None
        if rec.get('url'):
            orig_dl = download(rec['url'], orig_dest, tries=1, fast=True) if os.environ.get('TRY_ORIGINAL') else {'ok': False, 'error': 'original-host attempt skipped in fast pass (upload.wikimedia.org returned HTTP 429 during audit); 1920px Wikimedia rendition used'}; captured.append({'kind': 'original', **orig_dl})
            if not orig_dl.get('ok'): orig_dest = None
        # choose source for web: prefer original, else thumb
        if orig_dl and orig_dl.get('ok'):
            src_path = orig_dest; orig_status = 'downloaded (sha256 recorded)'
        elif src_dl and src_dl.get('ok'):
            src_path = src_dest; orig_status = 'not downloaded: ' + str((orig_dl or {}).get('error', 'n/a')) + ' — 1920px rendition used instead (source page URL & original sha1/size recorded)'
        else:
            manifest['stations'][sid] = {'stationId': sid, 'error': 'all downloads failed', 'captured': captured}; json.dump(manifest, open(MANIFEST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('DL FAIL', sid); continue
        web_dest = os.path.join(d, 'web.jpg')
        try:
            info = process_image(src_path, web_dest)
        except Exception as e:
            manifest['stations'][sid] = {'stationId': sid, 'error': 'decode failed: %s' % str(e)[:120], 'captured': captured}; json.dump(manifest, open(MANIFEST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('DECODE FAIL', sid); continue
        lic = rec.get('licenseShort') or ''
        chosen = {
            'title': rec['title'], 'fileName': rec['title'].replace('File:', ''), 'descriptionUrl': rec.get('descriptionurl'), 'originalUrl': rec.get('url'), 'renditionUrlUsed': (src_dl or {}).get('url'),
            'artist': rec.get('artist', ''), 'credit': rec.get('credit', ''), 'licenseShort': lic, 'licenseUrl': rec.get('licenseUrl', ''), 'licenseStatus': lic_status(lic),
            'originalWidth': rec.get('width'), 'originalHeight': rec.get('height'), 'originalBytes': rec.get('size'), 'originalSha1FromApi': rec.get('sha1'),
            'description': rec.get('description', ''), 'categoriesFromApi': rec.get('categories', ''), 'dateTimeOriginal': rec.get('dateTime', ''), 'foundIn': rec.get('foundBy') or rec.get('term') or 'search',
            'sourceRetrieval': {'renditionOf': os.path.relpath(src_path, ROOT).replace('\\', '/'), 'originalDownload': orig_status, 'attemptsLog': captured},
            'sourceFile': {'path': os.path.relpath(src_path, ROOT).replace('\\', '/'), 'bytes': (orig_dl if orig_dl and orig_dl.get('ok') else src_dl)['bytes'], 'sha256': (orig_dl if orig_dl and orig_dl.get('ok') else src_dl)['sha256'], 'width': info['sourceWidth'], 'height': info['sourceHeight'], 'format': info['sourceFormat']},
            'webFile': {'path': os.path.relpath(web_dest, ROOT).replace('\\', '/'), 'bytes': info['webBytes'], 'sha256': info['webSha256'], 'width': info['webWidth'], 'height': info['webHeight'], 'format': info['webFormat'], 'decodeOk': info['decodeOk']},
            'checked': False, 'visualCheck': None, 'metadataCheck': None, 'licenseWarning': None if lic_status(lic) == 'commons-listed-open-license' else '授权未确认：公开再利用前须先获得权利人许可',
            'sourceStoredAt': NOW()
        }
        # alternates (keep records + thumbnails)
        alts = []
        for alt_title in s.get('alternates', []):
            ar = idx.get(alt_title)
            if not ar: alts.append({'title': alt_title, 'status': 'metadata-missing'}); continue
            ap = os.path.join(THUMBS, '%s__%s.jpg' % (sid, ar.get('pageid') or abs(hash(alt_title)) % 10**8))
            adl = None
            if not os.path.exists(ap):
                adl = download(ar.get('thumburl'), ap, tries=2, min_bytes=2500); time.sleep(1.2)
            alts.append({'title': alt_title, 'pageid': ar.get('pageid'), 'artist': ar.get('artist', ''), 'licenseShort': ar.get('licenseShort', ''), 'descriptionUrl': ar.get('descriptionurl'), 'originalUrl': ar.get('url'),
                         'thumbFile': os.path.relpath(ap, ROOT).replace('\\', '/') if os.path.exists(ap) else None, 'bytes': os.path.getsize(ap) if os.path.exists(ap) else None, 'sha256': sha256_bytes(open(ap, 'rb').read()) if os.path.exists(ap) else None,
                         'status': s.get('alternateReasons', {}).get(alt_title, 'candidate kept for comparison; not selected as station hero photo'), 'downloadError': (adl or {}).get('error')})
        manifest['stations'][sid] = {'stationId': sid, 'name': s.get('name', ''), 'chosen': chosen, 'selectionReason': s.get('reason', ''), 'alternates': alts,
                                     'candidatesRecord': 'photos/candidates/%s.json; data/research/targeted/%s.json' % (sid, sid), 'updatedAt': NOW()}
        manifest['generatedAt'] = NOW()
        json.dump(manifest, open(MANIFEST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('OK %-22s %s | web %dx%d %dKB | src %dx%d | lic %s | orig: %s' % (sid, title[:50].encode('unicode_escape').decode()[:70], info['webWidth'], info['webHeight'], info['webBytes']//1024, info['sourceWidth'], info['sourceHeight'], lic.encode('unicode_escape').decode()[:20], ('ok' if orig_dl and orig_dl.get('ok') else 'thumb-only').encode()), flush=True)
        time.sleep(1.5)
if __name__ == '__main__':
    main()
