# -*- coding:utf-8 -*-
import sys,json,re,urllib.parse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'/'python'))
from bs4 import BeautifulSoup
R=Path(__file__).resolve().parents[1]
plan=json.loads((R/'photos'/'photo-plan.json').read_text(encoding='utf-8'))
rows=[]
for entry in plan:
 sid=entry['id'];source=R/'research'/'photos'/'raw-html'/(sid+'.html');pic=R/'photos'/'final'/(sid+'.jpg')
 if not pic.exists() or not source.exists():
  rows.append({'id':sid,'error':'missing jpeg or source html'});continue
 soup=BeautifulSoup(source.read_text(encoding='utf-8'),'html.parser');row={'id':sid}
 aut=soup.select_one('#fileinfotpl_aut')
 if aut:row['artist']=aut.find_parent('tr').get_text(' ',strip=True)
 lic=soup.select_one('.licensetpl_short');row['license']=lic.get_text(' ',strip=True) if lic else '未确认开放许可'
 raw=source.read_text(encoding='utf-8');m=re.search('"wgCategories":(\[.*?\]),',raw)
 if m:
  try:row['wikiCategories']=json.loads(m.group(1))
  except Exception:row['parseCategoryFailed']=True
 row['page']='https://commons.wikimedia.org/wiki/File:'+urllib.parse.quote(entry['name'].replace(' ','_'),safe="():_,&'!$")
 row['permission_notice']='checked仅表示画面和元数据核验；未证明另行商业授权，许可不足已标明'
 rows.append(row);print(sid,row.get('artist'),row['license'],flush=True)
(R/'research'/'photo-metadata.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
