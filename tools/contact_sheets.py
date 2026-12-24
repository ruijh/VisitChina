# -*- coding: utf-8 -*-
"""合并候选照片并生成联系表，供目视核对每个候选是否与景点吻合"""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'assets', 'raw')
OUT = os.path.join(ROOT, 'anhui-map', 'verify')
os.makedirs(OUT, exist_ok=True)

def _valid(fp):
    try:
        Image.open(fp).convert('RGB')
        return True
    except Exception:
        return False


merged = {}
for f in ['candidates.json', 'candidates.p1.json', 'candidates.p2.json', 'candidates.p3.json', 'candidates.p4.json', 'candidates.partial.json']:
    p = os.path.join(RAW, f)
    if os.path.exists(p):
        d = json.load(open(p, encoding='utf-8'))
        for k, v in d.items():
            v = [c for c in v if os.path.exists(os.path.join(RAW, c['file'])) and _valid(os.path.join(RAW, c['file']))]
            cur = merged.setdefault(k, [])
            seen = {c['title'] for c in cur}
            for c in v:
                if c['title'] not in seen:
                    cur.append(c)
                    seen.add(c['title'])
json.dump(merged, open(os.path.join(RAW, 'candidates.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

cfg = json.load(open(os.path.join(ROOT, 'data', 'attractions.json'), encoding='utf-8'))
order = [a['id'] for a in cfg['attractions']]
names = {a['id']: a['name'] for a in cfg['attractions']}
short = [(k, len(merged.get(k, []))) for k in order if len(merged.get(k, [])) < 2]
print('候选不足 2 张:', short)

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
except Exception:
    font = small = ImageFont.load_default()

CW, CH, PAD, LABEL = 250, 168, 8, 30
ROWS = 6
items = [(k, merged.get(k, [])) for k in order]
for si in range(0, len(items), ROWS):
    chunk = items[si:si + ROWS]
    W = PAD + 4 * (CW + PAD)
    H = PAD + len(chunk) * (CH + LABEL + PAD)
    sheet = Image.new('RGB', (W, H), (18, 24, 32))
    dr = ImageDraw.Draw(sheet)
    for ri, (aid, cands) in enumerate(chunk):
        y0 = PAD + ri * (CH + LABEL + PAD)
        head = aid + '  ' + names.get(aid, '') + '  (' + str(len(cands)) + ' 张)'
        dr.text((PAD, y0), head, fill=(255, 220, 120), font=font)
        for ci in range(4):
            x0 = PAD + ci * (CW + PAD)
            cell = Image.new('RGB', (CW, CH), (30, 40, 52))
            if ci < len(cands):
                c = cands[ci]
                try:
                    im = Image.open(os.path.join(RAW, c['file'])).convert('RGB')
                    im.thumbnail((CW, CH), Image.LANCZOS)
                    cell.paste(im, ((CW - im.width) // 2, (CH - im.height) // 2))
                except Exception:
                    dr.text((x0 + 6, y0 + LABEL + 6), 'ERR', fill=(255, 80, 80), font=small)
            sheet.paste(cell, (x0, y0 + LABEL))
            if ci < len(cands):
                c = cands[ci]
                via = str(c.get('via', ''))[:18]
                desc = str(c.get('desc') or c.get('title', ''))[:24]
                dr.text((x0 + 4, y0 + LABEL + 4), '#' + str(ci) + ' ' + via, fill=(255, 255, 255), font=small)
                dr.text((x0 + 4, y0 + LABEL + CH - 18), desc, fill=(190, 220, 235), font=small)
    out = os.path.join(OUT, 'sheet_' + str(si // ROWS + 1).zfill(2) + '.jpg')
    sheet.save(out, quality=82)
print('总候选', sum(len(v) for v in merged.values()), '张 /', len(merged), '个景点')
