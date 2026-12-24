import pathlib,json,datetime,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from pipeline.http_utils import ROOT,download
sources={"url":"https://cdn.jsdelivr.net/npm/three@0.160.1/build/three.min.js","parts":[{"name":"Line2","url":"https://esm.sh/three@0.160.1/examples/jsm/lines/Line2.js"},{"name":"LineSegments2","url":"https://esm.sh/three@0.160.1/examples/jsm/lines/LineSegments2.js"},{"name":"LineSegmentsGeometry","url":"https://esm.sh/three@0.160.1/examples/jsm/lines/LineSegmentsGeometry.js"},{"name":"LineMaterial","url":"https://esm.sh/three@0.160.1/examples/jsm/lines/LineMaterial.js"},{"name":"LineGeometry","url":"https://esm.sh/three@0.160.1/examples/jsm/lines/LineGeometry.js"}]}
ledger=[]
r=download(sources['url'],ROOT/'vendor/three.min.js');ledger.append(r)
for p in sources['parts']:
  r=download(p['url'],ROOT/'vendor'/(p['name']+'.js'));ledger.append(r)
(ROOT/'vendor/sources.json').write_text(json.dumps(ledger,indent=2),encoding='utf-8')
print(json.dumps(ledger,indent=2))
