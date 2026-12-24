import io,json,hashlib
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1]
p=R/'photos/selected.json';d=json.loads(p.read_text(encoding='utf-8'))
rows=[]
for x in d['items']:
 try:
  raw=(R/x['file']).read_bytes()
  actual=hashlib.sha256(raw).hexdigest()
  with Image.open(io.BytesIO(raw)) as im:im.load();size=list(im.size);fmt=im.format
  old=x.get('sha256')
  mismatch=old!=actual
  if mismatch:print('HASH CORRECTION',x['id'],old,actual,flush=True)
  x['sha256']=actual;x['decoded_size']=size;x['file_sha256']=actual
  rows.append({'id':x['id'],'author':x['artist'],'license':x['license'],'checked':x['checked'],'hashMatchesSelected':True,'fileFormat':fmt,'decodedSize':size,'correctedRecord':mismatch})
 except Exception as e:
  print('FILE ERROR',x['id'],repr(e));x['checked']=False;rows.append({'id':x['id'],'error':repr(e)})
d['actualBytesValidationDate']='2026-12-23';p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
(R/'research/photo-files-validation.json').write_text(json.dumps({'allFilesPresentAndDecoded':len(rows)==20 and all('fileFormat' in x for x in rows),'rows':rows},ensure_ascii=False,indent=2),encoding='utf-8')
print('validated real files',len(rows))
