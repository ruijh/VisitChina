// 投影与高程场
export const CENTER = { lng: 118.25, lat: 25.95 }; // 福建 bbox 115.6-120.9E, 23.2-28.7N 的中心
export const SCALE = 18.0; // 每纬度对应的场景单位
const COS = Math.cos((CENTER.lat * Math.PI) / 180);

export function project(lng, lat) {
  return { x: (lng - CENTER.lng) * COS * SCALE, z: -(lat - CENTER.lat) * SCALE };
}

export function unproject(x, z) {
  return { lng: x / (COS * SCALE) + CENTER.lng, lat: -z / SCALE + CENTER.lat };
}

export const BASE_Y = 0.18; // 海平面高度；地形起伏幅度由 data.relief 给出

export function createHeightField(grid, relief) {
  const { nx, ny, step, lng0, lat0, hmax } = grid;
  const bin = atob(grid.heights);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  const h = new Int16Array(bytes.buffer);
  const k = relief / hmax; // 每米对应的场景单位

  // 高度查询与渲染网格的三角剖分完全一致（每个格子沿「东南-西北」对角线 b-c 切成两个三角形），
  // 这样贴地线条与图钉不会在陡坡处沉到地形下面。双线性插值做不到这一点。
  // 格点 (i, j)：a=(i,j) 在西南，b=(i+1,j) 东南，c=(i,j+1) 西北，d=(i+1,j+1) 东北。
  function atGrid(fx, fy) {
    const x0 = Math.max(0, Math.min(nx - 2, Math.floor(fx)));
    const y0 = Math.max(0, Math.min(ny - 2, Math.floor(fy)));
    const tx = Math.max(0, Math.min(1, fx - x0));
    const ty = Math.max(0, Math.min(1, fy - y0));
    const a = h[y0 * nx + x0], b = h[y0 * nx + x0 + 1], c = h[(y0 + 1) * nx + x0], d = h[(y0 + 1) * nx + x0 + 1];
    // 三角形 1：a(0,0) b(1,0) c(0,1)；三角形 2：b(1,0) d(1,1) c(0,1)
    const m = tx + ty <= 1 ? a + (b - a) * tx + (c - a) * ty : d + (c - d) * (1 - tx) + (b - d) * (1 - ty);
    return BASE_Y + m * k;
  }

  function sample(lng, lat) {
    return atGrid((lng - lng0) / step, (lat - lat0) / step);
  }

  function sampleXZ(x, z) {
    const g = unproject(x, z);
    return sample(g.lng, g.lat);
  }

  return { sample, sampleXZ, atGrid, hmax, nx, ny, k };
}
