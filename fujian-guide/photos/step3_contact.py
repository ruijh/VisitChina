# -*- coding: utf-8 -*-
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, 'photos', 'candidates')
OUT = os.path.join(CAND, 'sheets'); os.makedirs(OUT, exist_ok=True)
dl = json.load(open(os.path.join(CAND, 'downloads.json'), encoding='utf-8'))
try: FONT = lambda sz: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', sz)
except OSError: FONT = lambda sz: ImageFont.load_default()
only = sys.argv[1] if len(sys.argv) > 1 else None
for sid, block in dl.items():
    if only and sid != only: continue
    items = [x for x in block['items'] if x.get('status') == 'ok']
    if not items: continue
    CW, CH = 520, 360; cols = 2; rows = (len(items) + 1) // 2
    sheet = Image.new('RGB', (cols * CW, rows * (CH + 26)), (18, 24, 32))
    dr = ImageDraw.Draw(sheet); f = FONT(18)
    for n, it in enumerate(items):
        im = Image.open(os.path.join(ROOT, it['file'])).convert('RGB')
        im.thumbnail((CW - 8, CH - 4), Image.LANCZOS)
        x = (n % cols) * CW + (CW - im.width) // 2; y = (n // cols) * (CH + 26) + 2
        sheet.paste(im, (x, y))
        dr.text(((n % cols) * CW + 8, (n // cols) * (CH + 26) + CH + 1), f"[{it['candIndex']}] {it['w']}x{it['h']}", fill=(255, 220, 120), font=f)
    out = os.path.join(OUT, sid + '.jpg'); sheet.save(out, quality=86)
    print('sheet', sid, len(items), sheet.size, out, flush=True)