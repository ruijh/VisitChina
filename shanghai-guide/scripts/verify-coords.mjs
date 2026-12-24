// 用 OSM（WGS-84）独立核对各景点坐标，输出候选点位
const EP = 'https://maps.mail.ru/osm/tools/overpass/api/interpreter';
const list = [
  ['bund', '外滩', 31.2400, 121.4906],
  ['oriental_pearl', '东方明珠', 31.2397, 121.4998],
  ['shanghai_tower', '上海中心大厦', 31.2335, 121.5056],
  ['yu_garden', '豫园', 31.2272, 121.4920],
  ['disneyland', '上海迪士尼乐园', 31.1440, 121.6570],
  ['nanjing_road', '南京路步行街', 31.2337, 121.4760],
  ['jingan_temple', '静安寺', 31.2238, 121.4460],
  ['shanghai_museum', '上海博物馆', 31.2285, 121.4750],
  ['xintiandi', '新天地', 31.2190, 121.4750],
  ['tianzifang', '田子坊', 31.2085, 121.4675],
  ['wukang_mansion', '武康大楼', 31.2040, 121.4365],
  ['science_museum', '上海科技馆', 31.2158, 121.5425],
  ['china_art_museum', '中华艺术宫', 31.1860, 121.4900],
  ['natural_history_museum', '上海自然博物馆', 31.2362, 121.4590],
  ['ocean_aquarium', '上海海洋水族馆', 31.2405, 121.5010],
  ['xujiahui_cathedral', '徐家汇天主堂', 31.1930, 121.4380],
  ['swfc', '上海环球金融中心', 31.2347, 121.5075],
  ['waibaidu_bridge', '外白渡桥', 31.2440, 121.4900],
  ['s1933', '1933老场坊', 31.2670, 121.4880],
  ['m50', 'M50', 31.2500, 121.4520],
  ['zhujiajiao', '朱家角', 31.1130, 121.0530],
  ['sheshan', '佘山国家森林公园', 31.0960, 121.1970],
  ['qibao', '七宝老街', 31.1560, 121.3500],
  ['wild_animal_park', '上海野生动物园', 31.0556, 121.7200]
];
const R = 0.06;
const dist = (a, b, c, d) => Math.hypot((c - a) * 95.2, (d - b) * 111.2);
for (const [id, name, lat, lng] of list) {
  const q = '[out:json][timeout:30];nwr["name"="' + name + '"](' + (lat - R).toFixed(4) + ',' + (lng - R).toFixed(4) + ',' + (lat + R).toFixed(4) + ',' + (lng + R).toFixed(4) + ');out center tags;';
  let got = [];
  for (let a = 0; a < 3 && !got.length; a++) {
    try {
      const res = await fetch(EP, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'User-Agent': 'MCodeMap/1.0' }, body: new URLSearchParams({ data: q }) });
      const t = await res.text();
      if (t.trim().startsWith('<')) throw new Error('html');
      got = JSON.parse(t).elements || [];
    } catch (e) { await new Promise((r) => setTimeout(r, 2500)); }
  }
  const rows = got.map((e) => {
    const c = e.type === 'node' ? e : e.center;
    const tg = e.tags;
    return { type: e.type, lat: c ? +c.lat.toFixed(5) : null, lng: c ? +c.lon.toFixed(5) : null, name: tg.name, en: tg['name:en'] || '', kind: tg.tourism || tg.building || tg.leisure || tg.amenity || tg.historic || tg.shop || '', d: c ? Math.round(dist(lat, lng, c.lat, c.lon)) : null };
  }).sort((a, b) => (a.d ?? 1e9) - (b.d ?? 1e9)).slice(0, 4);
  console.log('# ' + id + ' ' + name + ' mine=' + lat + ',' + lng + ' hits=' + rows.length);
  for (const r of rows) console.log('   ' + r.type + ' ' + r.lat + ',' + r.lng + ' d=' + r.d + 'm [' + r.kind + '] ' + r.name + ' / ' + r.en);
  if (!rows.length) console.log('   (none)');
}