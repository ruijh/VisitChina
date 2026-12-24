p = r'E:\3D地图\fujian-guide\scripts\build_data.py'
s = open(p, encoding='utf-8').read()
a = "'licenseWarning': ph.get('licenseWarning', ''), 'usageConfirmed': ph.get('usageConfirmed', True),"
b = "'licenseWarning': ph.get('licenseWarning', ''), 'usageConfirmed': ph.get('usageConfirmed', True), 'checked': bool(ph.get('checked')), 'checkedScope': ph.get('checkedScope', ''), 'licenseUrl': ph.get('licenseUrl', ''), 'sha256': ph.get('sha256', ''),"
assert a in s, 'not found'
s = s.replace(a, b)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched build_data.py')