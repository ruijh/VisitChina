# -*- coding: utf-8 -*-
import os, json, sys
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, 'photos', 'candidates'); OUT = os.path.join(ROOT, 'photos', 'review'); os.makedirs(OUT, exist_ok=True)
picks = json.loads(open(os.path.join(ROOT, 'research', 'picks_tmp.json'), encoding='utf-8').read())
CW, CH, LBL = 440, 310, 24
def sheet(fname, group):
    rows = (len(group) + 2) // 3
    im = Image.new('RGB', (CW * 3, (CH + LBL) * rows), (20, 20, 20)); d = ImageDraw.Draw(im)
    for i, (sid, idx) in enumerate(group):
        r, c = i // 3, i % 3; x, y = c * CW, r * (CH + LBL)
        fp = os.path.join(CAND, '%s_%d.jpg' % (sid, idx)); lbl = '%s_%d' % (sid, idx)
        if os.path.exists(fp):
            t = Image.open(fp).convert('RGB'); sz = t.size; t.thumbnail((CW - 6, CH - 4)); im.paste(t, (x + 3, y + LBL + 2)); lbl += ' %dx%d' % sz
        else: lbl += ' MISSING'
        d.rectangle([x, y, x + CW, y + LBL], fill=(0, 0, 0)); d.text((x + 6, y + 6), lbl, fill=(255, 255, 0))
    im.save(os.path.join(OUT, fname), quality=86)
for gi in range(0, len(picks), 6):
    g = picks[gi:gi+6]; fn = 'picks_%d_%s.jpg' % (gi // 6, g[0][0]); sheet(fn, g); print(fn)
