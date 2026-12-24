# -*- coding: utf-8 -*-
import ast
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'scripts/normalize_geo.py';txt=src.read_text(encoding='utf-8')
t=ast.parse(txt)
for n in t.body:
 if isinstance(n,ast.FunctionDef):
  print(n.name,ast.get_source_segment(txt,n)[:2200])
