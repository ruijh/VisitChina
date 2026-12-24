# -*- coding: utf-8 -*-
from pathlib import Path
import ast
p=Path(__file__).resolve().parents[1]/"scripts"/"build_data.py"
t=ast.parse(p.read_text(encoding="utf-8"))
for n in t.body:
 if isinstance(n,list):pass
 elif isinstance(n,ast.Function) :
  print(n.name,ast.get_source_segment(p.read_text(encoding="utf-8"),n)[:2000])
