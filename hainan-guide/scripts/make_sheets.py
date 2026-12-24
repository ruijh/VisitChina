# -*- coding: utf-8 -*-
"""Build contact sheets of candidate photos for visual verification (3 stations x 3 candidates per sheet)."""
import os, sys, json
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, 'photos', 'candidates'); OUT = os.path.join(ROOT, 'photos', 'review'); os.makedirs(OUT, exist_ok=True)
j = json.load(open(os.path.join(ROOT, 'research', 'photo_candidates.json'), encoding='utf-8'))
ids = sys.argv[1:] if len(sys.argv) > 1 else list(j.keys())
CW, CH, LBL = 440, 300, 26
def sheet(fname, group):
    W, H = CW * 3, (CH + LBL) * 3
    im = Image.new('RGB', (W, H), (20, 20, 20)); d = ImageDraw.Draw(im)
    for r, sid in enumerate(group):
        for c in range(3):
            fp = os.path.join(CAND, '%s_%d.jpg' % (sid, c))
            x, y = c * CW, r * (CH + LBL)
            lbl = '%s_%d' % (sid, c)
            if os.path.exists(fp):
                try:
                    t = Image.open(fp).convert('RGB'); t.thumbnail((CW - 6, CH - 4)); im.paste(t, (x + 3, y + LBL + 2))
                    lbl += ' %dx%d' % Image.open(fp).size
                except Exception as e: lbl += ' ERR'
            else: lbl += ' (missing)'
            d.rectangle([x, y, x + CW, y + LBL], fill=(0, 0, 0)); d.text((x + 6, y + 6), lbl, fill=(255, 255, 0))
    im.save(os.path.join(OUT, fname), quality=82)
    return os.path.join(OUT, fname)
groups = [ids[i:i+3] for i in range(0, len(ids), 3)]
for gi, g in enumerate(groups):
    print('sheet', gi, g, '->', os.path.basename(sheet('sheet_%d_%s.jpg' % (gi, g[0]), g)))
