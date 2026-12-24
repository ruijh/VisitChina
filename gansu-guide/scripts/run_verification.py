# -*- coding: utf-8 -*-
"""End-to-end runs only this project's material audits and real browser actions."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PROVINCE=ROOT.name.removesuffix('-guide')
report={'province':PROVINCE,'commands':[],'issues':[]}
def run(cmd):
 result=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
 report['commands'].append({'cmd':cmd,'exitCode':result.returncode,'stdout':result.stdout[-15000:],'stderr':result.stderr[-5000:]})
 print(result.stdout[-8000:])
 if result.stderr:print(result.stderr[-2500:])
 if result.returncode:
  report['issues'].append('command-failed: '+cmd[1])
  (ROOT/'verify'/'build-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
  raise SystemExit(result.returncode)
(ROOT/'verify').mkdir(exist_ok=True)
py=sys.executable
for name,args in [('输入与山水资料审计',[py,'scripts/audit_inputs.py']),('地形纹理与站点数据构建',[py,'scripts/build_data.py']),('单HTML离线打包',['node','scripts/build.mjs']),('HTML字节/来源/照片内联审计',[py,'scripts/audit_output.py']),('真实浏览器鼠标、触控、导览与iframe',['node','scripts/verify.mjs'])]:
 report['commands'].append({'stage':name});run(args)
report['pass']=not report['issues']
(ROOT/'verify'/'build-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('COMPLETE',report['pass'])
