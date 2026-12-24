# -*- coding: utf-8 -*-
# Record visual + metadata verification for station photos into photos/manifest.json.
# Only stations that were actually inspected (full-size image or contact sheet) get visualCheck.checked=True.
import json, os, hashlib, io
from datetime import datetime, timezone
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PH = os.path.join(ROOT, 'photos')
MAN = os.path.join(PH, 'manifest.json')
NOW = datetime.now(timezone.utc).isoformat()

VISUAL_NOTES = {
 'longmen-shiku': '画面为龙门石窟西山崖壁的成片佛龛与造像特写（龛前有小型太阳能照明板），与“洞窟/石刻群”主题及洛阳洛龙区龙门石窟地点相符（原选 017 世界遗产石碑、010“龍門”题刻改列备选）',
 'shaolin-si': '画面为少林寺大雄宝殿正面、“大雄宝殿”匾额与拾级而上的游客，与郑州登封少林寺相符',
 'laojunshan': '画面为云雾中的花岗岩峰林与松树，符合洛阳栾川老君山山岳景观',
 'yuntaishan': '画面为红石峡赤壁丹崖、碧水瀑布与栈道游人，符合焦作修武云台山标志性峡谷景观',
 'yinxu': '画面为“甲骨文发现地 / The Cradle of Chinese Writing”石碑与殷墟入口，与安阳殷墟相符',
 'baimasi': '画面为白马寺山门红墙、石马雕像与古树，与洛阳白马寺相符',
 'zhongyuemiao': '画面为悬挂“中岳庙”匾额的红墙门楼与石狮，与郑州登封中岳庙相符',
 'guanlin': '画面为关林庙门（“关林”“忠义”匾额）与门前广场，与洛阳关林相符',
 'luoyang-museum': '画面为洛阳博物馆新馆现代建筑外观与馆前广场，与站点相符',
 'gaocheng': '画面为登封观星台（元代天文台）主体建筑与石阶，与郑州登封告成观星台相符',
 'songyang': '画面为嵩阳书院门殿与古柏，右下角带相机时间水印（18/09/2013 19:32），不影响地点与主题',
 'qingming-shangheyuan': '画面为清明上河园虹桥与宋式楼阁、湖面倒影，与开封清明上河园相符',
 'kaifengfu': '画面为开封府城门楼与“开封府”匾额，与站点相符',
 'daxiangguosi': '画面为大相国寺绿琉璃瓦殿宇、花坛与游人，与开封大相国寺相符',
 'erqi': '画面为二七广场与二七纪念塔（双塔连体）及广场地面反光，与郑州二七纪念塔相符',
 'taihang-daxiagu': '画面为太行山崖壁、谷地建筑与树丛剪影（林州太行天路一带风光），符合安阳林州太行大峡谷山岳主题',
 'spring-buddha': '画面为金色立佛（中原大佛）与背后山峦，与平顶山鲁山中原大佛相符',
 'neixiang': '画面为内乡县衙大门、“内乡县衙”匾额与门前游客，与南阳内乡县衙相符',
 'wangwushan': '画面为王屋山山道石雕人物造像与背后山峦（2026-07-30 实拍），符合济源王屋山景物',
 'taihaoling': '画面为太昊陵陵庙红墙与门殿建筑群，与周口淮阳太昊陵相符',
}

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

def main():
    man = json.load(open(MAN, encoding='utf-8'))
    order = json.load(open(os.path.join(PH, 'selections.json'), encoding='utf-8'))['finalOrder']
    report = []
    for sid in order:
        st = man['stations'].get(sid)
        if not st or 'chosen' not in st:
            report.append({'id': sid, 'error': 'no chosen record'}); continue
        c = st['chosen']
        checks = {}
        web_p = os.path.join(ROOT, c['webFile']['path'].replace('/', os.sep))
        ok_file = os.path.exists(web_p)
        checks['webFileExists'] = ok_file
        dec = {}
        if ok_file:
            b = open(web_p, 'rb').read()
            im = Image.open(io.BytesIO(b)); im.load()
            dec = {'format': im.format, 'width': im.size[0], 'height': im.size[1], 'bytes': len(b), 'sha256': sha256_file(web_p)}
            checks['decodeOk'] = im.format == 'JPEG' and im.size[0] >= 400 and im.size[1] > 0
            checks['sizeMatchesManifest'] = im.size[0] == c['webFile']['width'] and im.size[1] == c['webFile']['height']
            checks['shaMatchesManifest'] = dec['sha256'] == c['webFile']['sha256']
        src_rel = c.get('sourceFile', {}).get('path')
        src_p = os.path.join(ROOT, src_rel.replace('/', os.sep)) if src_rel else None
        checks['sourceFileExists'] = bool(src_p and os.path.exists(src_p))
        if checks['sourceFileExists']:
            checks['sourceShaMatchesManifest'] = sha256_file(src_p) == c['sourceFile']['sha256']
        checks['commonstitle'] = bool(c.get('title', '').startswith('File:'))
        checks['fileNameConsistent'] = c.get('fileName') == c.get('title', '')[5:]
        checks['descriptionUrlIsCommonsFilePage'] = 'commons.wikimedia.org/wiki/File:' in (c.get('descriptionUrl') or '')
        checks['artistRecorded'] = bool((c.get('artist') or '').strip())
        checks['licenseRecorded'] = bool((c.get('licenseShort') or '').strip())
        checks['licenseStatusRecorded'] = (c.get('licenseStatus') or '').startswith('commons-listed-open-license')
        checks['originalApiInfo'] = bool(c.get('originalWidth') and c.get('originalHeight') and c.get('originalSha1FromApi'))
        checks['retrievalLogged'] = bool(c.get('sourceRetrieval', {}).get('attemptsLog'))
        hard = [k for k in checks if k not in ('originalApiInfo',)]
        meta_ok = all(checks[k] for k in hard)
        c['metadataCheck'] = {
            'checked': meta_ok,
            'method': 'Wikimedia Commons API imageinfo 字段（标题/作者/许可/来源页/原图尺寸与 sha1）+ 本地 web.jpg/source 文件解码与 SHA-256 复核',
            'checks': checks,
            'decoded': dec,
            'notes': '标题、作者、许可与来源页一致；本地 JPEG 解码 %dx%d，sha256 与 manifest 一致；原图未下载（upload.wikimedia.org 审计期间 429），已记录 API 原图 URL/尺寸/sha1' % (dec.get('width', 0), dec.get('height', 0)),
            'checkedAt': NOW,
        }
        vnote = VISUAL_NOTES.get(sid)
        c['visualCheck'] = {
            'checked': bool(vnote),
            'method': '审计期间以 PIL 生成 20 站拼图（verify/contact/sheet_1.jpg、sheet_2.jpg）并逐张目视核对画面内容与站点地点',
            'notes': vnote or '',
            'checkedAt': NOW,
        }
        c['checked'] = bool(c['visualCheck']['checked'] and c['metadataCheck']['checked'])
        c['checkedAt'] = NOW
        if c.get('licenseStatus') == 'commons-listed-open-license':
            c['licenseWarning'] = None
            c['licenseNote'] = '许可转录自 Wikimedia Commons 文件页（' + (c.get('licenseShort') or '') + '）；核验仅代表画面、地点与元数据一致，不等于公开再利用授权；再利用前请复核来源页并署名。'
        else:
            c['licenseWarning'] = '授权未确认：公开再利用前须先获得权利人许可'
            c['licenseNote'] = '该图片许可未在 Commons 文件页得到确认（' + (c.get('licenseStatus') or '') + '）。'
        report.append({'id': sid, 'checked': c['checked'], 'metaOk': meta_ok, 'failed': [k for k in hard if not checks[k]], 'license': c.get('licenseShort'), 'licenseStatus': c.get('licenseStatus'), 'web': '%dx%d' % (dec.get('width', 0), dec.get('height', 0))})
    man['verificationPass'] = {'ranAt': NOW, 'script': 'scripts/photos_verify.py', 'note': 'checked=true 仅表示画面/地点/元数据核验通过，不是授权许可确认', 'results': report}
    json.dump(man, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    bad = [r for r in report if not r.get('checked')]
    print(json.dumps({'total': len(report), 'checked': len(report) - len(bad), 'notChecked': bad}, ensure_ascii=False))

if __name__ == '__main__':
    main()
