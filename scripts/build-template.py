# -*- coding: utf-8 -*-
"""通用省份模板复制器：只复制本省内源码/包配置，不复制数据、研究和照片。
用法：python scripts/build-template.py --target=../another-guide --uid=another --name=省名
也支持单个 JSON 对象作为唯一参数；默认读取脚本工作区的 hubei-guide。
目标必须是新目录，以免覆盖其他 worker 的工作。模板内 ROOT 均来自 __file__ 自有目录。
"""
import argparse
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('metadata', nargs='?', help='所有参数的 JSON 对象')
parser.add_argument('--target')
parser.add_argument('--source', default=os.path.join(ROOT, '..', 'hubei-guide'))
parser.add_argument('--uid', default='hubei')
parser.add_argument('--name', '--province', dest='province', default='湖北')
parser.add_argument('--center-lng', type=float, default=112.1)
parser.add_argument('--center-lat', type=float, default=31.05)
parser.add_argument('--scale', type=float, default=19.0)
parser.add_argument('--count', type=int, default=20)
cli = parser.parse_args()
if cli.metadata:
    meta = json.loads(cli.metadata)
    if not isinstance(meta, dict):
        parser.error('metadata 必须是 JSON 对象')
    target = meta.get('target', cli.target)
    source = meta.get('source', cli.source)
    uid = str(meta.get('uid', cli.uid)).lower()
    province = str(meta.get('name', meta.get('province', cli.province)))
    center_lng = float(meta.get('centerLng', meta.get('center_lng', cli.center_lng)))
    center_lat = float(meta.get('centerLat', meta.get('center_lat', cli.center_lat)))
    scale = float(meta.get('scale', cli.scale))
    count = int(meta.get('count', cli.count))
else:
    target, source, uid, province = cli.target, cli.source, cli.uid.lower(), cli.province
    center_lng, center_lat, scale, count = cli.center_lng, cli.center_lat, cli.scale, cli.count
if not target:
    parser.error('--target 必须为新的目标目录')
if not re.fullmatch('[a-z][a-z0-9_]*', uid):
    parser.error('uid 只能是小写字母开头的 [a-z0-9_] 标识')
if not province or not re.fullmatch('[\u3400-\u9fff]+', province):
    parser.error('name 必须是中文省名')
if scale <= 0 or not 1 <= count <= 100:
    parser.error('scale 须为正值，count 须为 1—100')
source = os.path.abspath(os.path.join(ROOT, source))
target = os.path.abspath(os.path.join(ROOT, target))
rel = os.path.relpath(target, source)
protected = rel != os.curdir and rel.split(os.sep)[0] in ('data', 'research', 'photos', 'build', 'dist', 'node_modules')
if protected:
    parser.error('目标不能位于源项目的数据、研究、照片或构建目录')
if os.path.exists(target):
    parser.error('目标目录已存在，拒绝覆盖：' + target)
for rel_path in ('src', 'scripts/build.mjs', 'scripts/build_data.py', 'package.json'):
    if not os.path.exists(os.path.join(source, rel_path)):
        parser.error('模板源缺少：' + rel_path)

def copy_code_tree(src, dst):
    """tree 内只含源码文件，显式拒绝敏感省份目录与缓存。"""
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        if name in ('data', 'research', 'photos', 'build', 'dist', 'node_modules', '__pycache__') or name.endswith('.pyc'):
            raise RuntimeError('源码目录不应包含：' + os.path.join(src, name))
        src_path, dst_path = os.path.join(src, name), os.path.join(dst, name)
        if os.path.isdir(src_path):
            copy_code_tree(src_path, dst_path)
        else:
            shutil.copyfile(src_path, dst_path)

def transform(text):
    center = 'export const CENTER = { lng: %s, lat: %s };' % (center_lng, center_lat)
    replacements = (
        ('__HUBEI_DATA__', '__' + uid.upper() + '_DATA__'),
        ('__hubeiMap', '__' + uid + 'Map'),
        ('hubei-guide', uid + '-guide'),
        ('hubei-3d-travel-map.html', uid + '-3d-travel-map.html'),
        ('hubei_full.json', uid + '_full.json'),
        ('hubei_outline.json', uid + '_outline.json'),
        ("choices=['hubei']", "choices=['" + uid + "']"),
        ("default='hubei'", "default='" + uid + "'"),
        ('共 20 站', '共 %d 站' % count),
        ('全部 20 站', '全部 %d 站' % count),
        ('定义 20 站', '定义 %d 站' % count),
        ('20 个不重复的站点', '%d 个不重复的站点' % count),
        ('输出 20 站', '输出 %d 站' % count),
        ('20 个真实景点', '%d 个真实景点' % count),
        ('EXPECTED_STATIONS = 20', 'EXPECTED_STATIONS = %d' % count),
        ('.size !== 20', '.size !== %d' % count),
        ('length !== 20', 'length !== %d' % count),
        ('export const CENTER = { lng: 112.1, lat: 31.05 };', center),
        ('export const SCALE = 19.0;', 'export const SCALE = %s;' % scale),
        ('湖北', province),
    )
    for old, new in replacements:
        text = text.replace(old, new)
    return text

try:
    copy_code_tree(os.path.join(source, 'src'), os.path.join(target, 'src'))
    os.makedirs(os.path.join(target, 'scripts'))
    for name in ('build.mjs', 'build_data.py'):
        shutil.copyfile(os.path.join(source, 'scripts', name), os.path.join(target, 'scripts', name))
    for name in ('package.json', 'package-lock.json'):
        if os.path.isfile(os.path.join(source, name)):
            shutil.copyfile(os.path.join(source, name), os.path.join(target, name))
    for name in ('src/index.template.html', 'src/main.js', 'src/geo.js', 'scripts/build.mjs', 'scripts/build_data.py'):
        fp = os.path.join(target, *name.split('/'))
        with open(fp, 'rb') as f:
            raw = f.read().decode('utf-8-sig')
        newline = '\r\n' if '\r\n' in raw else '\n'
        with open(fp, 'wb') as f:
            f.write(re.sub('\r?\n', newline, transform(raw)).encode('utf-8'))
    for pkg_name in ('package.json', 'package-lock.json'):
        pkg_path = os.path.join(target, pkg_name)
        if not os.path.isfile(pkg_path):
            continue
        with open(pkg_path, 'rb') as file:
            raw = file.read().decode('utf-8-sig')
        newline = '\r\n' if '\r\n' in raw else '\n'
        pkg = json.loads(raw)
        pkg['name'] = uid + '-guide'
        if isinstance(pkg.get('packages'), dict) and '' in pkg['packages']:
            pkg['packages']['']['name'] = uid + '-guide'
        if pkg_name == 'package.json':
            pkg.get('scripts', {}).pop('verify', None)
        for deps_name in ('dependencies', 'devDependencies'):
            deps = pkg.get(deps_name, {})
            for dep in ('playwright', 'playwright-core', 'puppeteer-core', 'sharp'):
                deps.pop(dep, None)
        with open(pkg_path, 'wb') as file:
            file.write((json.dumps(pkg, ensure_ascii=False, indent=2) + newline).replace('\n', newline).encode('utf-8'))
except Exception:
    shutil.rmtree(target)
    raise
print(json.dumps({'target': target, 'uid': uid, 'province': province, 'count': count,
                  'centerLng': center_lng, 'centerLat': center_lat, 'scale': scale}, ensure_ascii=False, indent=2))
