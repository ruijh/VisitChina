# -*- coding: utf-8 -*-
"""最终选图核对表：按导览顺序展示每个景点实际嵌入的照片"""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, 'anhui-map', 'build')
OUT = os.path.join(ROOT, 'anhui-map', 'verify')
d = json.load(open(os.path.join(BUILD, 'data.json'), encoding='utf-8'))
by = {a['id']: a for a in d['attractions']}
order = [by[i] for i in d['order']]

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
except Exception:
    font = small = ImageFont.load_default()

CW, CH, PAD, LABEL, COLS = 260, 176, 8, 26, 5
ROWS = 7
for si in range(0, len(order), ROWS * COLS):
    chunk = order[si:si + ROWS * COLS]
    rows = (len(chunk) + COLS - 1) // COLS
    W = PAD + COLS * (CW + PAD)
    H = PAD + rows * (CH + LABEL + PAD)
    sheet = Image.new('RGB', (W, H), (16, 22, 30))
    dr = ImageDraw.Draw(sheet)
    for k, a in enumerate(chunk):
        r, c = divmod(k, COLS)
        x0 = PAD + c * (CW + PAD)
        y0 = PAD + r * (CH + LABEL + PAD)
        t = d['tiers'][a['tier']]
        head = str(si + k + 1) + '. ' + a['name'] + '  [' + a['tier'] + ']'
        dr.text((x0, y0), head, fill=t['color'], font=font)
        cell = Image.new('RGB', (CW, CH), (28, 38, 50))
        p = a.get('photo')
        if p:
            im = Image.open(os.path.join(BUILD, p['file'])).convert('RGB')
            im.thumbnail((CW, CH), Image.LANCZOS)
            cell.paste(im, ((CW - im.width) // 2, (CH - im.height) // 2))
            dr.text((x0 + 3, y0 + LABEL + CH - 16), (p.get('artist') or '')[:26], fill=(200, 225, 240), font=small)
        else:
            dr.text((x0 + 6, y0 + LABEL + 6), '无照片', fill=(255, 90, 90), font=small)
        sheet.paste(cell, (x0, y0 + LABEL))
    sheet.save(os.path.join(OUT, 'final_' + str(si // (ROWS * COLS) + 1) + '.jpg'), quality=84)
print('最终选图', len(order), '张；核对表已生成')
