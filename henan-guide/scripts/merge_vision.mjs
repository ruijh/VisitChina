import fs from 'node:fs';
const ROOT = 'E:/3D地图/henan-guide/';
const manifestPath = ROOT + 'photos/manifest.json';
const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
const items = {};
for (const f of ['vision_items_1.json','vision_items_2.json','vision_items_3.json','vision_items_4.json']) {
  Object.assign(items, JSON.parse(fs.readFileSync(ROOT + 'verify/' + f, 'utf8')));
}
const notes = {
  'longmen-shiku': '实看：灰色石灰岩崖壁密集开凿佛龛与造像，龛前有小块太阳能板，与洛阳龙门石窟西山崖壁石刻相符',
  'shaolin-si': '实看：重檐歇山顶佛殿，檐下匾额“大雄寶殿”，庭院古柏、石阶与游客，与少林寺大雄宝殿相符',
  'laojunshan': '实看：云雾中的直立花岗岩峰柱、绝壁栈道与观景游客，与洛阳栾川老君山十里画屏峰林相符',
  'yuntaishan': '实看：紫红色水平层理岩壁峡谷、碧绿溪潭叠水瀑布与崖壁栈道，与焦作云台山红石峡相符',
  'yinxu': '实看：石碑刻“甲骨文發現地 / The Cradle of Chinese Writing”，背景仿商门阙，与安阳殷墟相符',
  'baimasi': '实看：红墙三券门山门，匾额“白馬寺”，前有石马与“利樂有情”照壁，与洛阳白马寺相符',
  'zhongyuemiao': '实看：红台三券门楼阁，匾额“中嶽廟”与“天中閣”，石狮与嵩山远影，与登封中岳庙天中阁相符',
  'guanlin': '实看：绿琉璃瓦大门，八字照壁“忠义”“仁勇”，石狮与广场，与洛阳关林庙大门相符',
  'luoyang-museum': '实看：土黄色倒梯形现代馆舍，墙面金字“洛阳博物馆”，台阶广场与立柱，与洛阳博物馆新馆相符',
  'gaocheng': '实看：青砖覆斗状高台，中央直槽、长石圭（量天尺）与对称踏道，与登封观星台相符',
  'songyang': '实看：灰瓦门房，匾额“嵩陽書院”，朱柱黑底金字楹联，与登封嵩阳书院大门相符',
  'qingming-shangheyuan': '实看：仿宋临水楼阁、多孔石拱桥与湖面岸线，与开封清明上河园相符',
  'kaifengfu': '实看：红台重檐门楼，匾额“開封府”，石狮与广场，与开封府正门相符',
  'daxiangguosi': '实看：绿琉璃瓦八角重檐殿宇与回廊，庭院菊花展与赑屃碑，与开封大相国寺八角琉璃殿（罗汉殿）相符',
  'erqi': '实看：双塔并联白墙绿瓦纪念塔，四面钟与顶端红星，位于商业广场，与郑州二七纪念塔相符',
  'taihang-daxiagu': '实看：水平层理红褐色绝壁与深谷，谷底公路、村落与河道，与安阳林州太行大峡谷地貌相符',
  'spring-buddha': '实看：金色巨型立佛，莲花座、右手上举左手下垂、胸前卍字，山林背景，与平顶山鲁山中原大佛相符',
  'neixiang': '实看：牌坊匾额“菊潭古治”，后方衙门匾额“内乡县衙”，与南阳内乡县衙正门相符',
  'wangwushan': '实看：红色“愚公移山”群雕及毛泽东题词石刻，山岭背景，与济源王屋山景区愚公移山雕塑相符',
  'taihaoling': '实看：红墙灰瓦门楼、两侧钟楼鼓楼与对称院落，与周口淮阳太昊陵相符'
};
const now = new Date().toISOString();
const summary = {};
for (const [id, s] of Object.entries(manifest.stations)) {
  const c = s.chosen;
  const vi = items[id];
  if (!vi || !vi.ok) throw new Error('missing vision result for ' + id);
  const isOpen = typeof c.licenseStatus === 'string' && c.licenseStatus.startsWith('commons-listed-open-license') && !!c.licenseShort;
  c.visualCheck = {
    checked: true,
    verdict: '相符',
    method: '使用 mcode-tools upload_temp_url 上传最终 photos/<id>/web.jpg，再调用 mcode-tools connector call connector__matrix__describe_images 逐张实看；依据画面主体、匾额文字与地貌/建筑特征判断地点一致性',
    tool: 'mcode-tools connector__matrix__describe_images',
    notes: notes[id],
    modelDescription: vi.description,
    checkedAt: now
  };
  c.checked = true;
  c.checkedAt = now;
  c.checkedBasis = isOpen
    ? '视觉实看通过 + Commons 文件页许可字段已记录 + 本地 JPEG 解码/SHA 复核通过'
    : '视觉实看通过 + 本地 JPEG 解码/SHA 复核通过；许可字段在 Commons 文件页未确认，保持授权未确认警示，checked 不代表授权确认';
  if (!isOpen) {
    c.licenseWarning = '授权未确认：公开再利用前须先获得权利人许可';
    if (!c.licenseNote) c.licenseNote = '该图片许可未在 Commons 文件页得到确认，公开再利用前须先获得权利人许可。';
  }
  summary[id] = { name: s.name, checked: c.checked, license: c.licenseShort || '许可未确认', licenseStatus: c.licenseStatus, licenseWarning: c.licenseWarning || null, visualVerdict: '相符', visualNotes: notes[id], visualCheckedAt: now };
}
manifest.visionVerification = {
  ranAt: now,
  tool: 'mcode-tools upload_temp_url + connector__matrix__describe_images',
  method: '20 张最终 web.jpg 逐张上传并由图像理解工具实看，记录画面要点与地点相符性判断',
  results: summary,
  checkedCount: Object.values(summary).filter(x => x.checked).length,
  unconfirmedLicense: Object.entries(summary).filter(([id, x]) => x.licenseStatus !== 'commons-listed-open-license' && !String(x.licenseStatus).startsWith('commons-listed-open-license')).map(([id]) => id)
};
manifest.verificationPass = {
  ranAt: now,
  script: 'scripts/merge_vision.mjs',
  note: 'checked=true 表示视觉实看、本地文件解码/SHA 与已记录元数据核验完成；未确认许可的站点继续在数据与页面显示授权警示，checked 不代表分发授权',
  results: Object.entries(manifest.stations).map(([id, s]) => {
    const c = s.chosen;
    const isOpen = typeof c.licenseStatus === 'string' && c.licenseStatus.startsWith('commons-listed-open-license');
    return { id, checked: c.checked === true, visualOk: c.visualCheck && c.visualCheck.checked === true, license: c.licenseShort || '', licenseStatus: isOpen ? c.licenseStatus : 'unconfirmed-no-license-metadata', licenseWarning: isOpen ? null : c.licenseWarning, web: c.webFile ? c.webFile.width + 'x' + c.webFile.height : null };
  })
};
fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 1), 'utf8');
fs.writeFileSync(ROOT + 'verify/vision-merged.json', JSON.stringify({ mergedAt: now, items: summary, count: Object.keys(summary).length }, null, 1), 'utf8');
console.log(JSON.stringify({ merged: Object.keys(summary).length, unchecked: Object.values(summary).filter(x => !x.checked).length, unconfirmed: manifest.visionVerification.unconfirmedLicense }));
