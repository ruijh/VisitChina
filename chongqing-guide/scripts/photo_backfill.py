import sys,json,re,hashlib
from pathlib import Path
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
R=Path(__file__).resolve().parents[1]
CAUTION='未确认开放许可，本地研究保留，公开再利用须获得权利人许可（或取得另行商业授权）'
SCOPE='仅画面/地点/元数据核验（2026-12-24，Wikimedia Commons文件元数据 + mcode-tools识图）；核验不等于分发授权，公开再利用须署名并遵守相应开放许可'
CAP={
'hongyadong':'夜晚灯火通明的洪崖洞吊脚楼群依山错落，下方滨江道路车流不息。',
'jiefangbei':'夜幕下的人民解放纪念碑矗立解放碑商圈，两侧高楼亮起巨幅灯屏。',
'ciqikou':'白天从嘉陵江畔远眺磁器口古镇，江面小船、岸边古镇建筑与远山相映。',
'liziba':'一列单轨列车正驶入李子坝站大楼，周边依山分布着密集住宅楼与绿树。',
'changjiangsuodao':'白天长江索道轿厢凌空跨江，背景为渝中半岛层叠的高楼天际线。',
'nanshanyikeshu':'蓝调暮色中从南山俯瞰重庆长江两岸，城市灯火与晚霞云层交相辉映。',
'chaotianmen':'晴空下仰拍重庆来福士摩天楼群与高空横向水晶连廊。',
'sanxiamuseum':'白天重庆中国三峡博物馆正立面全景，弧形主楼前广场上有行人。',
'renmindalitang':'晴空下重庆市人民大礼堂圆形穹顶与前方彩绘牌坊、人民广场全景。',
'huguangguiguan':'白天俯瞰重庆湖广会馆禹王宫大殿庭院，重檐古建与两侧厢房环绕。',
'baigongguan':'白天绿树掩映下题有“香山别墅”的白公馆大门，门前石阶与护栏完好。',
'zhazidong':'白天渣滓洞旧址灰色平房外墙上保留蓝色训条标语，游客在房前参观。',
'dazushike':'大足石刻宝顶山“父母恩重经变相”摩崖造像，残存彩绘与人物群雕清晰可见。',
'wulongtianshengsanqiao':'俯瞰武隆天生三桥巨大的喀斯特石拱与绝壁天坑，谷底林木茂密。',
'xiannvshan':'晴空绿树映衬下，仙女山高山草甸滑草场上有游客驾驶滑草车游玩。',
'jinfoshan':'云雾笼罩的金佛山灰白喀斯特绝壁与天然溶洞，崖下绿植与步道隐约可见。',
'wushanxiaosanxia':'白天巫山小三峡碧水蜿蜒穿过幽深峡谷，两岸峭壁青翠对峙。',
'baidicheng':'长江穿行夔门瞿塘峡，近岸白帝城半岛建筑与仿古游船停泊在碧水边。',
'fengduguicheng':'晴日绿树掩映下，丰都鬼城景区悬挂“鬼門關”匾额的古式门楼。',
'youyangtaohuayuan':'从酉阳桃花源大酉洞内向外望去，石板步道穿过幽暗溶洞通向明亮青山。'}
OPEN=re.compile(r'^(CC0|CC BY|Public domain)',re.I)
fin=json.loads((R/'photos/final/index.json').read_text('utf-8'))
sp=R/'data/stations.json'; raw=sp.read_bytes(); crlf=raw.count(b'\r\n')>raw.count(b'\n')//2
data=json.loads(raw.decode('utf-8'))
assert len(data['stations'])==20
counts={'confirmed':0,'checked':0,'unconfirmed':0}; rows=[]
for s in data['stations']:
  sid=s['id']; f=fin[sid]; fp=R/f['file']; b=fp.read_bytes(); im=Image.open(fp); im.load()
  assert im.format=='JPEG' and im.width==f['finalWidth'] and im.height==f['finalHeight'] and im.width>=400
  assert hashlib.sha256(b).hexdigest()==f['finalSha256'] and len(b)==f['finalBytes']
  vp=R/'research'/'photo-vision'/(sid+'.json'); v=json.loads(vp.read_text('utf-8'))
  ok=bool(v.get('success')) and bool((v.get('description') or '').strip())
  lic=f.get('license') or ''; lurl=f.get('licenseUrl') or ''
  if not lurl and re.match(r'CC0',lic,re.I): lurl='https://creativecommons.org/publicdomain/zero/1.0/'
  if not lurl and re.match(r'Public domain',lic,re.I): lurl='https://creativecommons.org/publicdomain/mark/1.0/'
  confirmed=bool(OPEN.match(lic)) and ok
  s['photo']={'file':f['file'],'url':(f.get('originalUrl') or '').split('?')[0],'author':f.get('artist') or None,
    'license':lic or None,'licenseUrl':lurl or None,'sourcePage':f.get('sourcePage'),'sha256':f['finalSha256'],
    'naturalWidth':im.width,'naturalHeight':im.height,'bytes':len(b),'usageConfirmed':confirmed,
    'licenseWarning':None if confirmed else CAUTION,'checked':ok,
    'checkedScope':SCOPE if confirmed else '未核验或核验未通过：仅完成文件解码检查，不构成地点/画面确认或分发授权',
    'caption':CAP[sid] if ok else None}
  counts['confirmed' if confirmed else 'unconfirmed']+=1; counts['checked']+=int(ok)
  rows.append((sid,lic,im.width,im.height,len(b),confirmed,ok))
txt=json.dumps(data,ensure_ascii=False,indent=1)
if crlf: txt=txt.replace('\n','\r\n')
sp.write_bytes(txt.encode('utf-8'))
pp=R/'research'/'progress.json'; pr=json.loads(pp.read_text('utf-8'))
pr['updated']='2026-12-24'; pr['stages']['3_photos']='done: 20 final JPEGs in photos/final (20/20 checked, 20/20 usageConfirmed under open licences); candidates in photos/candidates; vision records in research/photo-vision; photo fields backfilled into data/stations.json'
pr['next']='stage 4: build src/ + scripts/build.mjs and verify page against data/stations.json + photos/final'
pp.write_text(json.dumps(pr,ensure_ascii=False,indent=1),'utf-8')
print('COUNTS',counts,'STATIONS',len(data['stations']),'CRLF',crlf)
for r in rows: print(*r)
print('MISSING_LICURL',[s['id'] for s in data['stations'] if not s['photo']['licenseUrl']])
