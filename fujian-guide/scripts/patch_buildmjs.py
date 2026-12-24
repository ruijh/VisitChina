p = r'E:\3D地图\fujian-guide\scripts\build.mjs'
s = open(p, encoding='utf-8').read()
a = "if (!a.coordNotes || !a.coordSource?.startsWith('http') || !a.summary || !a.booking || !Array.isArray(a.highlights) || a.highlights.length < 3 || !Array.isArray(a.tips) || a.tips.length < 3) {"
b = "if (!a.coordNotes || !a.coordSource || !a.objectKind || !a.summary || !a.practical?.ticket || !a.practical?.booking || !a.practical?.hours || !a.practical?.transport || !a.practical?.bestSeason || !a.practical?.duration || !Array.isArray(a.highlights) || a.highlights.length < 5 || !Array.isArray(a.tips) || a.tips.length < 3) {"
assert a in s, 'validation line not found'
s = s.replace(a, b)
a2 = "if (!a.photo || typeof a.photo.file !== 'string' || !/^photos\\/[^/\\\\]+\\.jpg$/i.test(a.photo.file)) {"
assert a2 in s, 'photo line not found'
b2 = "if (!a.photo || typeof a.photo.file !== 'string' || !/^photos\\/[^/\\\\]+\\.jpg$/i.test(a.photo.file) || !a.photo.artist || !a.photo.license || !a.photo.page || a.photo.checked !== true || !('licenseWarning' in a.photo) || a.photo.usageConfirmed !== true) {"
s = s.replace(a2, b2)
a3 = "a.photo.src = await b64(file, 'image/jpeg');"
b3 = "a.photo.src = await b64(file, 'image/jpeg');\n  if (a.photo.licenseWarning === '' && a.photo.usageConfirmed !== true) throw new Error('未确认开放许可的照片必须带明确警示：' + a.id);"
assert a3 in s, 'src line not found'
s = s.replace(a3, b3)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched build.mjs')