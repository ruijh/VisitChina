import json
log=json.load(open(r'E:\3D地图\guangdong-guide\data\photos\candidates\download-log.json',encoding='utf-8'))
ok=[x for x in log if x['result']['ok']]; fail=[x for x in log if not x['result']['ok']]
print('ok',len(ok),'fail',len(fail))
for x in fail: print('FAIL',x['id'],x['idx'],x['result']['error'],x['url'][:100])
from collections import Counter
print(Counter(x['id'] for x in ok))
for x in ok[:5]: print(x['id'],x['idx'],x['result']['size'],x['result']['bytes'])
