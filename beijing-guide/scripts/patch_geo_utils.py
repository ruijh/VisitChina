# -*- coding: utf-8 -*-
from pathlib import Path
p=Path(__file__).resolve().parents[1]/"scripts"/"normalize_geo.py"
s=p.read_text(encoding="utf-8")
s=s.replace("def conv(g):", "def conv_geojson(g):")
s=s.replace("return[", "return[")
p.write_text(s,encoding="utf-8")
