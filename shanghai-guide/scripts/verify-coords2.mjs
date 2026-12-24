// 续查剩余景点坐标（备用名称）
const EP = 'https://maps.mail.ru/osm/tools/overpass/api/interpreter';
const list = [
  ['shanghai_tower', '上海中心', 31.2335, 121.5056, 0.03],
  ['disneyland', '迪士尼', 31.1440, 121.6570, 0.05],
  ['science_museum', '上海科技馆', 31.2158, 121.5425, 0.03],
  ['xujiahui_cathedral', '天主堂', 31.1930, 121.4380, 0.02],
  ['s1933', '1933老场坊', 31.2670, 121.4880, 0.03],
  ['m50', 'M50', 31.2500, 121.4520, 0.03],
  ['zhujiajiao', '朱家角', 31.1130, 121.0530, 0.05],
  ['sheshan', '佘山', 31.0960, 121.1970, 0.05],
  ['qibao', '七宝', 31.1560, 121.3500, 0.04],
  ['wild_animal_park', '野生动物园', 31.0556, 121.7200, 0.05]
];
const dist = (a, b, c, d) => Math.hypot((c - a) * 95.2, (d - b) * 111.2);
for (const [id, name, lat, lng, R] of list) {
  const q = '[out:json][timeout:25];nwr["name"~"' + name + '"](' + (lat - R).toFixed(4) + ',' + (lng - R).toFixed(4) + ',' + (lat + R).toFixed(4) + ',' + (lng + R).toFixed(4) + ');out center tags;';
  let got = [];
  for (let a = 0; a < 2 && !got.length; a++) {
    try {
      const res = await fetch(EP, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'User-Agent': 'MCodeMap/1.0' }, body: new URLSearchParams({ data: q }) });
      const t = await res.text();
      if (t.trim().startsWith('<')) throw new Error('html');
      got = JSON.parse(t).elements || [];
    } catch (e) { await new Promise((r) => setTimeout(r, 2000)); }
  }
  const rows = got.map((e) => {
    const c = e.type === 'node' ? e : e.center;
    const tg = e.tags;
    return { type: e.type, lat: c ? +c.lat.toFixed(5) : null, lng: c ? +c.lon.toFixed(5) : null, name: tg.name, en: tg['name:en'] || '', kind: tg.tourism || tg.building || tg.leisure || tg.amenity || tg.historic || '', d: c ? Math.round(dist(lat, lng, c.lat, c.lon)) : null };
  }).sort((a, b) => (a.d ?? 1e9) - (b.d ?? 1e9)).slice(0, 4);
  console.log('# ' + id + ' ' + name + ' mine=' + lat + ',' + lng + ' hits=' + rows.length);
  for (const r of rows) console.log('   ' + r.type + ' ' + r.lat + ',' + r.lng + ' d=' + r.d + 'm [' + r.kind + '] ' + r.name + ' / ' + r.en);
  if (!rows.length) console.log('   (none)');
}