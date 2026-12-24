# -*- coding: utf-8 -*-
import json, os
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
log = [r for r in json.load(open(os.path.join(ROOT, "photos", "download-log.json"), encoding="utf-8")) if r.get("ok")]
out = os.path.join(ROOT, "photos", "contact"); os.makedirs(out, exist_ok=True)
try: F = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 16); FB = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 20)
except Exception: F = FB = ImageFont.load_default()
order = ["zhongshanling","mingxiaoling","fuzimiao","njmuseum","yuantouzhu","lingshan","yunlonghu","nanshanzhuhai","zhuozhengyuan","liuyuan","huqiu","zhouzhuang","langshan","huaguoshan","zhouenlai","redcrown","shouxihu","jinshansi","qinhu","xiangwang"]
for g in range(0, len(order), 4):
    sheet = Image.new("RGB", (1400, 1040), (16, 24, 34)); d = ImageDraw.Draw(sheet)
    for gi, sid in enumerate(order[g:g+4]):
        ox = (gi % 2) * 700; oy = (gi // 2) * 520
        d.rectangle([ox+2, oy+2, ox+698, oy+518], outline=(70, 100, 120), width=2)
        d.text((ox+12, oy+8), sid, font=FB, fill=(255, 210, 90))
        items = [r for r in log if r["station"] == sid]
        items.sort(key=lambda r: (0 if r["tag"].startswith("cand") else 1, r["tag"]))
        for i, r in enumerate(items[:4]):
            tx = ox + 10 + (i % 2) * 345; ty = oy + 42 + (i // 2) * 238
            try:
                im = Image.open(os.path.join(ROOT, r["file"])).convert("RGB")
                im.thumbnail((335, 195), Image.LANCZOS)
                sheet.paste(im, (tx + (335 - im.width)//2, ty + (195 - im.height)//2))
                d.text((tx, ty + 198), r["tag"] + " " + str(r["width"]) + "x" + str(r["height"]), font=F, fill=(225, 235, 240))
            except Exception as e: d.text((tx, ty+80), "ERR " + str(e)[:30], font=F, fill=(255, 100, 100))
    fn = os.path.join(out, "sheet_%d.jpg" % (g//4 + 1)); sheet.save(fn, quality=88); print(fn)
