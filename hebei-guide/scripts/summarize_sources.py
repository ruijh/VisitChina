import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for p in sorted((root/'research/source-meta').glob('hebei_*.json')):
 if p.name.endswith('.error.json'):continue
 d=json.loads(p.read_text('utf8'));es=d.get('entity',{}).get('entities',{})
 for q,e in es.items():
  cl=e.get('claims',{})
  def values(k):return [s.get('mainsnak',{}).get('datavalue',{}).get('value') for s in cl.get(k,[])]
  print(p.stem,q,e.get('labels',{}).get('en',{}).get('value'),e.get('labels',{}).get('zh',{}).get('value'),'coord',values('P625'),'img',values('P18'),'commonscat',values('P373'),'osm',values('P402'),'official',values('P856'),flush=True)
