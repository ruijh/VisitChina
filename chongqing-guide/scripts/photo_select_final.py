import sys,json,hashlib,shutil
from pathlib import Path
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
R=Path(__file__).resolve().parents[1]; C=R/'photos/candidates'; F=R/'photos/final'; F.mkdir(parents=True,exist_ok=True)
idx=json.loads((C/'index.json').read_text('utf-8'))
SEL={'hongyadong':4,'jiefangbei':1,'ciqikou':2,'liziba':3,'changjiangsuodao':1,'nanshanyikeshu':1,'chaotianmen':3,'sanxiamuseum':2,'renmindalitang':4,'huguangguiguan':4,'baigongguan':2,'zhazidong':2,'dazushike':1,'wulongtianshengsanqiao':2,'xiannvshan':1,'jinfoshan':1,'wushanxiaosanxia':3,'baidicheng':1,'fengduguicheng':2,'youyangtaohuayuan':2}
WHY={'hongyadong':'夜景吊脚楼全景，标志性最强','jiefangbei':'夜间纪念碑居中主体，辨识度最高','ciqikou':'嘉陵江畔古镇远眺，无水印','liziba':'单轨列车车头切入楼体瞬间，主体清晰','changjiangsuodao':'索道轿厢居中，背景渝中天际线','nanshanyikeshu':'南山高处俯瞰渝中半岛蓝调夜景，明确南山视角','chaotianmen':'来福士摩天楼群与水晶连廊正面，完工实景','sanxiamuseum':'博物馆正立面全景，构图端正','renmindalitang':'中轴对称正立面，圆形穹顶完整','huguangguiguan':'重庆湖广会馆禹王宫庭院，排除北京馆误配','baigongguan':'白公馆香山别墅牌楼正门','zhazidong':'看守所标语外墙，历史特征显著','dazushike':'宝顶山父母恩重经变相，无护栏遮挡','wulongtianshengsanqiao':'喀斯特天生石桥与峡谷全景','xiannvshan':'高山草甸与针叶林，南国草原风貌','jinfoshan':'喀斯特绝壁、溶洞与栈道云海','wushanxiaosanxia':'大宁河碧水两岸峭壁峡谷，排除桥梁/街景','baidicheng':'白帝城半岛与夔门瞿塘峡全景','fengduguicheng':'鬼门关牌楼全景，标志性强','youyangtaohuayuan':'大酉洞内向外“豁然开朗”视角'}
out={}; rows=[]
for sid,xi in SEL.items():
  c=next(x for x in idx[sid] if x['idx']==xi)
  src=R/c['file']; dst=F/(sid+'.jpg'); shutil.copyfile(src,dst)
  b=dst.read_bytes(); im=Image.open(dst); im.load()
  assert im.format=='JPEG' and im.width>=400 and im.height>=400,(sid,im.format,im.size)
  m={**c,'file':str(dst.relative_to(R)).replace('\\','/'),'finalSha256':hashlib.sha256(b).hexdigest(),'finalBytes':len(b),'finalWidth':im.width,'finalHeight':im.height,'selectReason':WHY[sid]}
  out[sid]=m; (F/(sid+'.json')).write_text(json.dumps(m,ensure_ascii=False,indent=1),'utf-8')
  rows.append((sid,c['idx'],c['license'],c['artist'][:24],im.width,im.height,len(b)))
(F/'index.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),'utf-8')
print('FINAL',len(out)); [print(*r) for r in rows]
