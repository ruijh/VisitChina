from pathlib import Path
import runpy,json,base64,io,hashlib,re
from PIL import Image
R=Path(__file__).resolve().parents[1]
runpy.run_path(str(R/'pipeline/build_evidence.py'))
extra=json.loads((R/'photos/raw_candidates/neimenggu_19/luanhe-guan-yongxin.json').read_text(encoding='utf-8'))
items=[x for x in json.loads((R/'data/selected.json').read_text(encoding='utf-8'))['items'] if x['id']!='neimenggu_19']
items.append(extra)
for x in items:
    p=R/x['file']
    with Image.open(p) as im:
        im.verify()
    with Image.open(p) as im:
        size=list(im.size)
        assert im.format=='JPEG' and len(im.getbands())>=3
    x['decoded_size']=size;x['decode_validated']=True;x['format']='JPEG'
    x['licenceConfirmed']=not ('授权未确认' in x.get('license',''))
    x['visual_review']='按原始文件页命名、地理摄影点与同景点元数据核对；此行不是独立AI视觉鉴定。'
    if x['id'] in ['neimenggu_18','neimenggu_19']:x['checked']=False
p=R/'data/selected.json';p.write_text(json.dumps({'status':'20_real_jpeg_decoded_one_permission_unconfirmed','items':items,'rule':'Every original candidate preserved; unconfirmed licence is visible in UI and is not silently removed.'},ensure_ascii=False,indent=2),encoding='utf-8')
evp=R/'data/runtime-evidence.json';ev=json.loads(evp.read_text(encoding='utf-8'))
with Image.open(R/extra['file']) as im:
    im=im.convert('RGB');im.thumbnail((1400,1100));bio=io.BytesIO();im.save(bio,'JPEG',quality=86,optimize=True)
ev['photos']['neimenggu_19']={'title':extra['title'],'artist':extra['artist'],'page':extra['page'],'license':extra['license'],'licenseUrl':None,'licenceConfirmed':False,'permissionWarning':'原报道未提供开放再发布许可；本地研究保留，公开再利用须先获得权利人许可。','sha256':extra['sha256'],'originalDecodedSize':extra['decoded_size'],'src':'data:image/jpeg;base64,'+base64.b64encode(bio.getvalue()).decode()}
evp.write_text(json.dumps(ev,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
content=json.loads((R/'research/station-content.json').read_text(encoding='utf-8'))
coords={x['id']:x for x in json.loads((R/'data/coords.json').read_text(encoding='utf-8'))['items']}
photos={x['id']:x for x in items}
season={'01':'夏季草原与初秋色彩为常见选择，受当年降水与温度影响','02':'全年以建筑与口岸景观为主，冬季注意严寒与开放调整','03':'夏秋湿地及林草色彩为常见选择，水位与秋色随年际变化','04':'夏季林区与秋季色彩为常见选择，冬季核实道路与园区开放','05':'全年文化参观，按天气和当日开放安排','06':'沙丘景观受风沙影响，避开高温、大风和沙尘天气','07':'夏季草甸为常见选择，注意年度降水差异','08':'夏季至初秋地质与草原景观为常见选择，雷雨季节注意高地安全','09':'温带草原季往返较常见，风雪天气谨慎','10':'秋季叶色为常见选择，具体时间随当年气候','11':'避开极端高温和风沙时段，不承诺某日一定适宜','12':'全年以宗教建筑景观为主，尊重宗教活动安排','13':'全年室内文化参观，依官方预约及闭馆公告','14':'全年文化参观，春秋户外院落较舒适','15':'春至秋山地建筑景观为常见选择，冬季注意冰雪','16':'春至秋适合建筑院落参观，具体依天气与开放','17':'春至秋山地自然观察较常见，防火期服从管理','18':'夏季草原为常见选择，花草和高度随年度水分条件','19':'夏秋榆林与河岸景观为常见选择，防火期限制优先','20':'夏秋湿地与候鸟观察较常见，生态水位不可预测'}
for a in json.loads((R/'data/attractions.json').read_text(encoding='utf-8'))['attractions']:
    n=a['id'][-2:];x=content[n];c=coords[a['id']]
    item={'id':a['id'],'reviewed':c['checked'],'summary':a['name']+'的图钉采用'+c['scopeNote']+'。原始实景、作者和版权状态在图注中逐站公开。','highlights':x['highlights'],'tips':x['tips'],'practical':{**content['_practical'],'transport':'图钉定位的是'+c['scopeNote']+'；实际导航应选择管理机构当日开放入口，不把摄影坐标当作车行目的地。','bestSeason':season[n],'duration':'本图不提供固定游玩时间；呼和浩特室内站通常需预留安检及馆舍参观，其他分散景区按当日交通、接驳与天气留足余量。'},'sources':[photos[a['id']]['page'],c['coordUrl']]}
    json.dumps(item,ensure_ascii=False)
    content.setdefault('_facts',[]).append(item)
(R/'data/facts.json').write_text(json.dumps({'status':'20_detailed_two_locations_regional','items':content['_facts'],'note':'Fixed live fees, hours and reservation claims are intentionally not fabricated.'},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'photos':len(items),'facts':len(content['_facts']),'allJPEGValid':True,'unconfirmed':['neimenggu_19']},ensure_ascii=False))
