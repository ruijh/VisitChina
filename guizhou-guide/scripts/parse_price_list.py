import os,json,hashlib,urllib.request,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=os.path.join(ROOT,'research'); URL='https://www.bijie.gov.cn/bm/bjsfzggw/zwgk/jghsf/zfdj/202502/P020250217539272668912.xlsx'
p=os.path.join(OUT,'gov_price_list_2025.xlsx')
req=urllib.request.Request(URL,headers={'User-Agent':'guizhou-guide-research/1.0'})
with urllib.request.urlopen(req,timeout=40) as r: b=r.read(); st=r.status
assert st==200 and b[:2]==b'PK'; open(p,'wb').write(b)
print('downloaded',len(b),hashlib.sha256(b).hexdigest())
rows=[]
try:
    import openpyxl
    wb=openpyxl.load_workbook(p,data_only=True,read_only=True); ws=wb[wb.sheetnames[0]]
    for row in ws.iter_rows(values_only=True):
        vals=[str(v).strip() if v is not None else '' for v in row]
        if any(vals): rows.append(vals)
except Exception as e:
    print('openpyxl unavailable/failed',e)
    import zipfile,xml.etree.ElementTree as ET,re
    z=zipfile.ZipFile(p); ss=[]
    if 'xl/sharedStrings.xml' in z.namelist():
        root=ET.fromstring(z.read('xl/sharedStrings.xml')); ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        for si in root.findall('m:si',ns): ss.append(''.join(t.text or '' for t in si.iter('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t')))
    sheet=[n for n in z.namelist() if n.startswith('xl/worksheets/sheet') and n.endswith('.xml')][0]; root=ET.fromstring(z.read(sheet)); ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    for row in root.iter(ns+'row'):
        vals={}
        for c in row.findall(ns+'c'):
            ref=c.get('r'); col=re.match(r'[A-Z]+',ref).group(0); v=c.find(ns+'v'); val=''
            if v is not None:
                val=ss[int(v.text)] if c.get('t')=='s' and int(v.text)<len(ss) else v.text
            vals[col]=val or ''
        if vals: rows.append([vals.get(chr(65+i),'') for i in range(16)])
json.dump({'sourceUrl':URL,'localFile':'research/gov_price_list_2025.xlsx','sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'fetchedAt':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'rows':rows},open(os.path.join(OUT,'gov_price_list_2025_rows.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('rows',len(rows))
kws=['黄果树','龙宫','天河潭','青岩','织金洞','百里杜鹃','梵净山','西江','镇远','肇兴','加榜','小七孔','万峰林','马岭河','赤水','娄山关','草海','韭菜坪','乌蒙','九龙洞']
for r in rows:
    s=' | '.join([x for x in r if x!=''])
    if any(k in s for k in kws) and ('门票' not in s or '景区' in s) and len(s)<500: print(s[:400])
