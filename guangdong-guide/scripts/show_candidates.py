import json,html,re
p=r'E:\3D地图\guangdong-guide\data\photos\candidates\all-candidates.json'
j=json.load(open(p,encoding='utf-8'))
def clean(s): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',html.unescape(html.unescape(s or '')))).strip()
for x in j:
    print('\n===',x['id'],x['name'],len(x['candidates']))
    for i,c in enumerate(x['candidates'][:8]):
        print(f" [{i}] {c['title']} | {c['width']}x{c['height']} | {c.get('license','')} | {clean(c.get('artist',''))[:36]} | thumb={str(c.get('thumburl'))[:70]}")
