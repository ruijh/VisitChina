# -*- coding: utf-8 -*-
import datetime,json,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1]
audit=json.loads((r/'research'/'independent-geography-audit.json').read_text(encoding='utf-8'))
if not audit.get('pass'): sys.exit('Independent geography audit is not a pass')
for d in ('photos','src','build','dist','verify','research'): (r/d).mkdir(exist_ok=True)
(r/'photos'/'README.json').write_text(json.dumps({'status':'pending-phase-3','usageConfirmed':False,'checked':False,'caution':'未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）','checkedMeaning':'仅表示画面/地点/元数据核验，不代表分发授权','note':'阶段1无景点照片；此记录不声明任何照片已取得或核验。'},ensure_ascii=False,indent=2),encoding='utf-8')
(r/'README.json').write_text(json.dumps({'name':'台湾20站中文交互式3D旅行地图','projectRoot':str(r),'currentPhase':1,'phase1Status':'complete','phase2Status':'pending','sourceIsolation':'本项目只读取台湾目录数据；通用构建与验收结构可参考，不跨省复用任何省域数据。','entry':'dist/taiwan-3d-travel-map.html','htmlReady':False,'finalBrowserVerified':False,'nextCommand':'阶段2：检索20站真实坐标与景点资料，写research证据和data/attractions.json。','regenerateAndAudit':'python scripts/prepare_geo.py; python scripts/audit_geo.py'},ensure_ascii=False,indent=2),encoding='utf-8')
(r/'phase-status.json').write_text(json.dumps({'phase':1,'status':'complete','geographyAuditPass':True,'auditFile':'research/independent-geography-audit.json','demTileCount':audit['dem']['tileCount'],'osmTileCount':audit['osm']['rawTileCount'],'osmFeatureCount':audit['osm']['featureCount'],'countyLevelAvailable':audit['countyLevel']['available'],'next':'阶段2：20站真实内容资料与坐标证据','htmlReady':False,'finalBrowserVerified':False,'completedAt':datetime.datetime.now(datetime.timezone.utc).isoformat()},ensure_ascii=False,indent=2),encoding='utf-8')
print('phase-1-status-written')
