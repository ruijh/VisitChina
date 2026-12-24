import sys, json
from PIL import Image, ImageChops
a = Image.open(sys.argv[1]).convert('RGBA')
b = Image.open(sys.argv[2]).convert('RGBA')
if a.size != b.size:
    print(json.dumps({"sizeMismatch": True, "sizeA": list(a.size), "sizeB": list(b.size), "changedPixels": -1}))
    sys.exit(0)
d = ImageChops.difference(a, b)
w, h = a.size
px = d.load()
changed = 0
any_nonzero = 0
maxd = 0
for y in range(h):
    for x in range(w):
        r, g, bl, al = px[x, y]
        m = max(r, g, bl)
        if m > 0:
            any_nonzero += 1
        if r + g + bl + al > 30:
            changed += 1
        if m > maxd:
            maxd = m
print(json.dumps({"width": w, "height": h, "pixels": w * h, "changedPixels": changed, "anyNonZeroPixels": any_nonzero, "maxChannelDiff": maxd, "thresholdSumDelta": 30}))
