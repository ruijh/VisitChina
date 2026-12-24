// 安徽 3D 旅游导览地图 —— 景点主配置
// tier: S=王牌（世界级/头部 5A） A=经典（5A/知名 4A） B=宝藏（小众高性价比）
// lat/lng 为初始值，最终以 data/facts_*.json 中核实后的坐标为准
export const ATTRACTIONS = [
  { id: 'huangshan', name: '黄山风景区', city: '黄山市', tier: 'S', lat: 30.1333, lng: 118.1667,
    kw: ['黄山', 'Huangshan', 'Mount Huangshan'] },
  { id: 'hongcun', name: '宏村', city: '黄山市', tier: 'S', lat: 30.0017, lng: 117.9869,
    kw: ['宏村', 'Hongcun', 'Hongcun village'] },
  { id: 'xidi', name: '西递', city: '黄山市', tier: 'S', lat: 29.9047, lng: 117.9886,
    kw: ['西递', 'Xidi', 'Xidi village'] },
  { id: 'jiuhuashan', name: '九华山', city: '池州市', tier: 'S', lat: 30.4833, lng: 117.8,
    kw: ['九华山', 'Jiuhua Mountain', 'Mount Jiuhua'] },
  { id: 'tianzhushan', name: '天柱山', city: '安庆市', tier: 'S', lat: 30.7167, lng: 116.45,
    kw: ['天柱山', 'Tianzhu Mountain Anhui', 'Mount Tianzhu'] },
  { id: 'tiantangzhai', name: '天堂寨', city: '六安市', tier: 'S', lat: 31.2, lng: 115.75,
    kw: ['天堂寨 金寨', '大别山 天堂寨', 'Tiantangzhai', '天堂寨'] },

  { id: 'huizhou_gucheng', name: '徽州古城', city: '黄山市', tier: 'A', lat: 29.87, lng: 118.43,
    kw: ['徽州古城', '歙县', 'Shexian', 'Huizhou Ancient City'] },
  { id: 'tangyue', name: '棠樾牌坊群·鲍家祠', city: '黄山市', tier: 'A', lat: 29.868, lng: 118.42,
    kw: ['棠樾', 'Tangyue', '棠樾牌坊群'] },
  { id: 'chengkan', name: '呈坎', city: '黄山市', tier: 'A', lat: 29.923, lng: 118.283,
    kw: ['呈坎', 'Chengkan', '呈坎古村'] },
  { id: 'xinanjiang', name: '新安江山水画廊', city: '黄山市', tier: 'A', lat: 29.72, lng: 118.3,
    kw: ['新安江', "Xin'an River", '深渡', '新安江山水画廊'] },
  { id: 'qiyunshan', name: '齐云山', city: '黄山市', tier: 'A', lat: 29.81, lng: 118.03,
    kw: ['齐云山', 'Qiyun Mountain', 'Mount Qiyun Anhui'] },
  { id: 'taipinghu', name: '太平湖', city: '黄山市', tier: 'A', lat: 30.35, lng: 117.98,
    kw: ['太平湖', 'Taiping Lake Anhui', '太平湖 黄山'] },
  { id: 'longchuan', name: '龙川景区', city: '宣城市', tier: 'A', lat: 29.99, lng: 118.55,
    kw: ['龙川 绩溪', 'Longchuan Jixi', '绩溪龙川'] },
  { id: 'langyashan', name: '琅琊山', city: '滁州市', tier: 'A', lat: 32.31, lng: 118.15,
    kw: ['琅琊山', 'Langya Mountain', '醉翁亭'] },
  { id: 'sanhe', name: '三河古镇', city: '合肥市', tier: 'A', lat: 31.55, lng: 117.23,
    kw: ['三河古镇', 'Sanhe Ancient Town', '三河 肥西'] },
  { id: 'chaohu', name: '巢湖', city: '合肥市', tier: 'A', lat: 31.55, lng: 117.5,
    kw: ['巢湖', 'Chaohu Lake', '姥山岛', '巢湖中庙'] },
  { id: 'caishiji', name: '采石矶', city: '马鞍山市', tier: 'A', lat: 31.66, lng: 118.47,
    kw: ['采石矶', 'Caishiji', '采石矶 马鞍山'] },
  { id: 'huaxilou', name: '花戏楼', city: '亳州市', tier: 'A', lat: 33.87, lng: 115.78,
    kw: ['花戏楼', 'Huaxilou', '亳州花戏楼'] },
  { id: 'balihe', name: '八里河', city: '阜阳市', tier: 'A', lat: 32.63, lng: 116.28,
    kw: ['八里河 颍上', '颍上', 'Balihe Anhui', '八里河'] },
  { id: 'wuhu_fangte', name: '芜湖方特旅游区', city: '芜湖市', tier: 'A', lat: 31.35, lng: 118.38,
    kw: ['芜湖方特', 'Fangte Wuhu', '方特 芜湖'] },

  { id: 'zhaji', name: '查济古村', city: '宣城市', tier: 'B', lat: 30.42, lng: 118.42,
    kw: ['查济', 'Zhaji village', '查济古村'] },
  { id: 'taohuatan', name: '桃花潭', city: '宣城市', tier: 'B', lat: 30.65, lng: 118.4,
    kw: ['桃花潭 泾县', '泾县 桃花潭', 'Taohuatan', '桃花潭'] },
  { id: 'huihang_gudao', name: '徽杭古道', city: '黄山市', tier: 'B', lat: 30.15, lng: 118.55,
    kw: ['徽杭古道', 'Huihang Ancient Road', '徽杭古道 绩溪'] },
  { id: 'yuliangba', name: '渔梁坝', city: '黄山市', tier: 'B', lat: 29.87, lng: 118.44,
    kw: ['渔梁坝', 'Yuliang Dam', '渔梁 歙县'] },
  { id: 'guiniujiang', name: '牯牛降', city: '池州市', tier: 'B', lat: 30.05, lng: 117.55,
    kw: ['牯牛降 祁门', '祁门', 'Guniujiang Anhui', '牯牛降'] },
  { id: 'taijidong', name: '太极洞', city: '宣城市', tier: 'B', lat: 30.93, lng: 119.45,
    kw: ['太极洞 广德', '广德', 'Taiji Cave Anhui', '太极洞'] },
  { id: 'baogongyuan', name: '包公园', city: '合肥市', tier: 'B', lat: 31.86, lng: 117.29,
    kw: ['包公园', '包公祠', '包拯 合肥', 'Baogong'] },
  { id: 'anhui_museum', name: '安徽博物院', city: '合肥市', tier: 'B', lat: 31.85, lng: 117.27,
    kw: ['安徽博物院', 'Anhui Museum', '安徽省博物馆'] },
  { id: 'shouxian', name: '寿县古城', city: '淮南市', tier: 'B', lat: 32.58, lng: 116.78,
    kw: ['寿县', 'Shouxian', '寿县古城墙'] },
  { id: 'bagongshan', name: '八公山', city: '淮南市', tier: 'B', lat: 32.63, lng: 116.83,
    kw: ['八公山', 'Bagong Mountain', '八公山 淮南'] },
  { id: 'caocao_yunbingdao', name: '曹操运兵道', city: '亳州市', tier: 'B', lat: 33.87, lng: 115.78,
    kw: ['曹操运兵道', '亳州 运兵道', '曹操 亳州'] }
];

// 自动导览路线：以合肥为起点的全省环线
export const TOUR_ORDER = [
  'anhui_museum', 'baogongyuan', 'sanhe', 'chaohu', 'wuhu_fangte', 'caishiji', 'langyashan',
  'shouxian', 'bagongshan', 'huaxilou', 'caocao_yunbingdao', 'balihe',
  'tiantangzhai', 'tianzhushan', 'jiuhuashan', 'guiniujiang', 'taipinghu',
  'huangshan', 'qiyunshan', 'hongcun', 'xidi', 'chengkan', 'huizhou_gucheng', 'yuliangba',
  'tangyue', 'xinanjiang', 'huihang_gudao', 'longchuan', 'zhaji', 'taohuatan', 'taijidong'
];

export const TIER_META = {
  S: { label: '王牌', desc: '世界级名片，必去', color: '#ffc24b', height: 1.0 },
  A: { label: '经典', desc: '国家级名胜，值得专程', color: '#35e0c2', height: 0.62 },
  B: { label: '宝藏', desc: '人少景美，高性价比', color: '#b28dff', height: 0.38 }
};
