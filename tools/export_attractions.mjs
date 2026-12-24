// 把 tools/attractions.mjs 导出为 JSON，供 Python 数据构建脚本读取
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ATTRACTIONS, TIER_META, TOUR_ORDER } from './attractions.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
await fs.writeFile(
  path.join(ROOT, 'data', 'attractions.json'),
  JSON.stringify({ attractions: ATTRACTIONS, tiers: TIER_META, order: TOUR_ORDER }, null, 2),
  'utf8'
);
console.log('data/attractions.json', ATTRACTIONS.length, '个景点');
