import re,html
s=open(r'E:\3D地图\guangdong-guide\research\lz_home.html',encoding='utf-8',errors='ignore').read()
imgs=re.findall(r'<img[^>]+>',s,flags=re.I)
print('imgs',len(imgs))
seen=set()
for tag in imgs:
    src=re.search(r'(?:data-original|data-src|src)=["\']([^"\']+)',tag); alt=re.search(r'alt=["\']([^"\']*)',tag)
    if src and ('.jpg' in src.group(1).lower() or '.jpeg' in src.group(1).lower()):
        u=src.group(1)
        if u not in seen:
            seen.add(u); print((alt.group(1) if alt else '')[:30],'|',u[:140])
