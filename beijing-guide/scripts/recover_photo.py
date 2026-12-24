from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]
p=R/'photos'/'photo-plan.json';arr=json.loads(p.read_text(encoding='utf-8'))
for row in arr:
 if row['id']=='beijing_18':row['name']="Beijing man and Shandingdong man statues in the Zhoukoudian Site Museum.jpg"
 if row['id']=='beijing 18'.replace(' ','_'):row['name']="Beijing man and Shandingdong man statues in the Zhoukoudian Site Museum.jpg"
p.write_text(json.dumps(arr,indent=2),encoding='utf-8')
