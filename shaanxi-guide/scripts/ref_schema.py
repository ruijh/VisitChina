import json,os
B=r'E:\3D地图\anhui-guide\data'
print(os.listdir(B))
d=json.load(open(os.path.join(B,'attractions.json'),encoding='utf-8'))
print(type(d).__name__, list(d.keys())[:10] if isinstance(d,dict) else len(d))
arr=d if isinstance(d,list) else d.get('attractions') or d.get('stations') or []
print('n',len(arr)); s=arr[0]
for k,v in s.items():
    t=type(v).__name__
    sv=json.dumps(v,ensure_ascii=False)
    print(' ',k,':',t,sv[:110])
