# -*- coding: utf-8 -*-
# Contact sheets of station web.jpg for visual verification (images only; no network).
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PH = os.path.join(ROOT, 'photos')
OUT = os.path.join(ROOT, 'verify', 'contact')
os.makedirs(OUT, exist_ok=True)

order = json.load(open(os.path.join(PH, 'selections.json'), encoding='utf-8'))['finalOrder']
only = sys.argv[1:] or None
cols, rows = 4, 3
cw, ch = 470, 380
labelh = 44
pad = 8

def font(sz):
    for f in ['C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/msyhbd.ttc', 'C:/Windows/Fonts/simhei.ttf', 'C:/Windows/Fonts/simsun.ttc']:
        if os.path.exists(f):
            try: return ImageFont.truetype(f, sz)
            except Exception: pass
    return ImageFont.load_default()

f1 = font(19); f2 = font(13)
items = [sid for sid in order if (not only or sid in only) and os.path.exists(os.path.join(PH, sid, 'web.jpg'))]
sheets = []
for si in range(0, len(items), cols * rows):
    chunk = items[si:si + cols * rows]
    W = cols * cw + (cols + 1) * pad
    H = rows * (ch + labelh) + (rows + 1) * pad
    sheet = Image.new('RGB', (W, H), (18, 20, 26))
    d = ImageDraw.Draw(sheet)
    for k, sid in enumerate(chunk):
        r, c = divmod(k, cols)
        x = pad + c * (cw + pad); y = pad + r * (ch + labelh + pad)
        im = Image.open(os.path.join(PH, sid, 'web.jpg')); im.load()
        ow, oh = im.size
        im.thumbnail((cw, ch), Image.LANCZOS)
        bg = Image.new('RGB', (cw, ch), (10, 11, 14))
        bg.paste(im, ((cw - im.width) // 2, (ch - im.height) // 2))
        sheet.paste(bg, (x, y))
        d.rectangle([x, y + ch, x + cw, y + ch + labelh], fill=(28, 32, 42))
        d.text((x + 8, y + ch + 4), sid, font=f1, fill=(255, 214, 120))
        d.text((x + 8, y + ch + 26), ('orig ' + str(ow) + 'x' + str(oh)), font=f2, fill=(170, 178, 190))
    fp = os.path.join(OUT, 'sheet_%d.jpg' % (si // (cols * rows) + 1))
    sheet.save(fp, 'JPEG', quality=86)
    sheets.append({'file': fp, 'items': chunk, 'size': sheet.size})
print(json.dumps({'sheets': sheets, 'total': len(items)}, ensure_ascii=False))
