// 广东全局配置：地理范围、世界坐标换算、图钉层级
export const CFG = {
  province: '广东',
  provinceEn: 'Guangdong',
  lon0: 109.45, lon1: 117.40, lat0: 20.0, lat1: 25.72,
  latC: 22.86,          // 投影中心纬度（与地形贴图 bbox 对齐）
  S: 11.2,              // 每 1° 纬度对应的世界单位
  landBase: 0.22,       // 陆地最低高度（高于水面）
  seaFloor: -0.5,       // 海床高度
  kElev: 5.2,           // 2000m 高程对应的世界单位（垂直夸张）
  heightScale: 2000,    // height.png R 通道对应的高程满量程（米）
  segX: 800,            // 地形网格横向分段
  fov: 35,
};

export const COSL = Math.cos(CFG.latC * Math.PI / 180);
export const LONC = (CFG.lon0 + CFG.lon1) / 2;
export const WORLD = {
  w: (CFG.lon1 - CFG.lon0) * COSL * CFG.S,
  h: (CFG.lat1 - CFG.lat0) * CFG.S,
};

export function ll2xz(lon, lat) {
  return [(lon - LONC) * COSL * CFG.S, -(lat - CFG.latC) * CFG.S];
}
export function xz2ll(x, z) {
  return [LONC + x / (COSL * CFG.S), CFG.latC - z / CFG.S];
}

export const TIERS = {
  S: { key: 'S', name: 'S 级 · 必去名片', short: '必去名片', color: '#ffc94d', height: 5.4, radius: 0.62, order: 0 },
  A: { key: 'A', name: 'A 级 · 国家级名胜', short: '国家级名胜', color: '#ff7a59', height: 3.9, radius: 0.5, order: 1 },
  B: { key: 'B', name: 'B 级 · 特色体验', short: '特色体验', color: '#3fd2ff', height: 2.6, radius: 0.42, order: 2 },
};
export const TIER_ORDER = ['S', 'A', 'B'];

export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
