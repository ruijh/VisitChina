# -*- coding: utf-8 -*-
import base64, hashlib, json, re, io
from pathlib import Path
from PIL import Image

ROOT=Path(r'E:\3D地图')
records=[]
for province in ('sichuan','gansu'):
    project=ROOT/(province+'-guide')
    filename=project/'dist'/(province+'-3d-travel-map.html')
    assert filename.is_file(), filename
    raw=filename.read_bytes()
    text=raw.decode('utf-8')
    actual_sha=hashlib.sha256(raw).hexdigest()
    audit=json.loads((project/'research/output-audit.json').read_text(encoding='utf-8-sig'))
    assert audit['sha256']==actual_sha and audit['passBeforeBrowser']
    desktop=json.loads((project/'verify/report.json').read_text(encoding='utf-8-sig'))
    embedding=json.loads((project/'verify/embed-mobile-report.json').read_text(encoding='utf-8-sig'))
    assert desktop['pass'] is True and embedding['pass'] is True
    assert len(desktop['stations'])==20 and not desktop['errors'] and not desktop['issues']
    assert all(all(st['checks'].values()) for st in desktop['stations'])
    assert desktop['checks']['completeTour']['on'] is False
    assert desktop['checks']['completeTour']['phase']=='done'
    assert desktop['checks']['stillPixel']==0
    assert desktop['checks']['noNetworkRequests'] is True
    assert embedding['externalRequests']==[] and embedding['errors']==[]
    assert embedding['checks']['mobile']['touch']>=1
    assert embedding['checks']['mobileOverflow'] is False
    marker=re.search(r'<script>\s*window\.__[A-Z]+_DATA__ = (.*?);\s*</script>',text,re.S)
    packed=json.loads(marker.group(1))
    assert len(packed['attractions'])==20
    for asset in ['terrain','normal','mask']:
        Image.open(io.BytesIO(base64.b64decode(packed['assets'][asset].split(',',1)[1]))).load()
    photo_files=sorted((project/'photos/final').glob('*.jpg'))
    assert len(photo_files)==20
    for a in packed['attractions']:
        img=Image.open(io.BytesIO(base64.b64decode(a['photo']['src'].split(',',1)[1])))
        img.load(); assert min(img.size)>=400
    assets=re.findall(r'<(?:script|img|iframe)[^>]+src=[\"\']https?://|<link[^>]+href=[\"\']https?://',text,re.I)
    assert not assets
    cross=re.findall(r'(hubei-guide|jiangxi-guide|hunan-guide|zhejiang-guide|sichuan-guide|gansu-guide)',text)
    assert not cross, f'Unexpected cross project path in {province}: {set(cross)}'
    canonical=json.loads((project/'research/osm-canonical-validation.json').read_text(encoding='utf-8-sig'))
    geographic=json.loads((project/'data/geo/research/geo-sources.json').read_text(encoding='utf-8-sig'))
    terrain=json.loads((project/'data/dem/tiles.json').read_text(encoding='utf-8-sig'))
    records.append({
      'province':province,'projectDirectory':str(project),'file':str(filename),'bytes':len(raw),'sha256':actual_sha,
      'stationCount':20,'realPhotoFiles':20,'embeddedPhotosAndTerrainDecoded':True,'runtimeNetworkDependencies':[],
      'directPhysicalGeoCrossProjectPaths':[], 'demSource':terrain.get('provider','Mapzen Terrarium / elevation-tiles-prod'),
      'demZoom':9,'demVerifiedTileCount':geographic['terrain'].get('verified_count',geographic['terrain'].get('actual_tile_count')),
      'osmZoom':(geographic['ofm'] if province=='sichuan' else geographic['openstreetmap'])['zoom'],'osmVerifiedTileCount':geographic['ofm']['tile_count'] if province=='sichuan' else geographic['openstreetmap']['actual_tile_count'],
      'osmCanonicalFeatureCounts':{k:v['validFeatures'] for k,v in canonical['layers'].items()},
      'sourceRecords':{k:str(project/rel) for k,rel in {
        'facts':'research/facts.json','coords':'research/coords.json','photos':'photos/selected.json',
        'geographicProvenance':'data/geo/research/geo-sources.json','canonicalOsmValidation':'research/osm-canonical-validation.json',
        'photoCompatibilityAndLabelNote':'照片核验不等于另行获得商业用授权；逐站署名和许可证保留于照片源清单和HTML单站详情。'
      }.items()},
      'verification':{
        'htmlEntityAudit':True,'desktop':{'pass':True,'stations':20,'tour':True,'terminalStops':True,'stillPixels':0,'collapsed':desktop['checks']['collapsed'],'clickSelected':desktop['checks']['clickSelected'],'noExternalRequests':True,'errors':[],'issues':[],'file':str(project/'verify/report.json')},
        'embedMobile':embedding,
        'adjacentPinRegression':{'file':str(project/'verify/pin-click-probe.json'),'pass':json.loads((project/'verify/pin-click-probe.json').read_text(encoding='utf-8-sig'))['pass']} if province=='sichuan' else 'testedByDesktop:mogao',
        'olderFailuresRetainedAt':str(project/'verify/pre-fix'),
      },
      'sourceDataNotes':[geographic['datav'].get('license_risk',geographic['datav'].get('license_note')),'景区代表点、游客中心、景点面积和入口的区别保留于coords.json；不将代表点当作导航或米级定位。','现行HTML已同步真实针头/针杆命中规则，并重新通过全部浏览器验收。']
    })
    if province=='gansu':
      selected=json.loads((project/'photos/selected.json').read_text(encoding='utf-8-sig'))['items']
      variants=[{'id':s['id'],'page':s['page'],'artist':s['artist'],'license':s['license']} for s in selected if '授权' in s['license'] or '未确认' in s['license']]
      assert any(x['id']=='guan_egou' for x in variants)
      records[-1]['photoRightsNotices']=variants
report={'title':'四川、甘肃独立离线3D旅行地图交付总账','status':'complete','htmlGeneration':'数据、应用、地形纹理和20站照片全部内联于HTML；不需要development server、node_modules或外部瓦片目录。','records':records,'browserHistory':'本轮最终桌面与iframe/移动验收均自然结束，pass:true；原始失败和超时报告保留在pre-fix目录，未改写为通过。'}
(ROOT/'delivery-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
for record in records:
    (Path(record['projectDirectory'])/'research/final-verification.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'pass':True,'provinces':[{'province':r['province'],'sha256':r['sha256'],'bytes':r['bytes']} for r in records]},ensure_ascii=False,indent=2))
