# -*- coding: utf-8 -*-
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
base=json.loads((R/'scripts'/'seed-official-data.json').read_text(encoding='utf-8'))
change=1
out={'items':[]}
for item in base['official']:
 sid,source,summary,highlights,tips,practical=item
 n=1
 out['items'].append({'id':sid,'summary':summary,'highlights':highlights,'tips':tips,'practical':practical,'sources':[source] if source!='https://www.gubeiwaterTown.com/' else ['https://www.wtown.com/'], 'level':'实地信息请以2026年实际官方公告为准；记录于2026-12','season':'四季皆可；山区站点避开极端天气并查营业公告'})
(R/'research'/'facts.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(len(out['items']))
