from pathlib import Path
r=Path(r"E:\3D地图\jiangxi-guide")
p=r/"scripts"/"build_data.py"
s=p.read_text(encoding="utf-8")
head=s[:s.index("# 城市：地级")];tail=s[s.index("# 江西19站"):];p.write_text(head+(r/"scripts"/"city-prefix.txt").read_text(encoding="utf-8")+"\n"+tail,encoding="utf-8")
print("updated");