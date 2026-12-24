// 浙江 3D 旅游导览地图 —— 景点主配置
// tier: S=王牌（世界级/头部 5A） A=经典（5A/知名 4A） B=宝藏（小众高性价比）
// lat/lng 为初始值，最终以 data/facts_*.json 中核实后的坐标为准
// tier: S=王牌（世界级/头部 5A） A=经典（5A/知名 4A） B=宝藏（小众高性价比）
// lat/lng 为初始值，最终以 data/facts_*.json 中核实后的坐标为准
export const ATTRACTIONS = [
  { id: 'xihu', name: '西湖', city: '杭州市', tier: 'S', lat: 30.243, lng: 120.148,
    kw: ['西湖','West Lake Hangzhou','断桥 西湖'] },
  { id: 'wuzhen', name: '乌镇', city: '嘉兴市', tier: 'S', lat: 30.745, lng: 120.487,
    kw: ['乌镇','Wuzhen','西栅 乌镇'] },
  { id: 'qiandao', name: '千岛湖', city: '杭州市', tier: 'S', lat: 29.605, lng: 119.04,
    kw: ['千岛湖','Qiandao Lake'] },
  { id: 'yandang', name: '雁荡山', city: '温州市', tier: 'S', lat: 28.35, lng: 121.07,
    kw: ['雁荡山','Yandang Mountain'] },
  { id: 'putuo', name: '普陀山', city: '舟山市', tier: 'S', lat: 30.008, lng: 122.387,
    kw: ['普陀山','Mount Putuo'] },
  { id: 'mogan', name: '莫干山', city: '湖州市', tier: 'S', lat: 30.6, lng: 119.87,
    kw: ['莫干山','Mount Mogan'] },
  { id: 'lingyin', name: '灵隐寺', city: '杭州市', tier: 'A', lat: 30.241, lng: 120.093,
    kw: ['灵隐寺','Lingyin Temple'] },
  { id: 'xitang', name: '西塘古镇', city: '嘉兴市', tier: 'A', lat: 30.941, lng: 120.887,
    kw: ['西塘','Xitang'] },
  { id: 'nanxun', name: '南浔古镇', city: '湖州市', tier: 'A', lat: 30.88, lng: 120.428,
    kw: ['南浔','Nanxun'] },
  { id: 'tiantai', name: '天台山', city: '台州市', tier: 'A', lat: 29.18, lng: 121.05,
    kw: ['天台山','Tiantai Mountain','国清寺'] },
  { id: 'shenxianju', name: '神仙居', city: '台州市', tier: 'A', lat: 28.73, lng: 120.69,
    kw: ['神仙居','Shenxianju'] },
  { id: 'nanxijiang', name: '楠溪江', city: '温州市', tier: 'A', lat: 28.09, lng: 120.67,
    kw: ['楠溪江','Nanxi River'] },
  { id: 'luxun_guli', name: '鲁迅故里', city: '绍兴市', tier: 'A', lat: 30, lng: 120.583,
    kw: ['鲁迅故里','Lu Xun Hometown','绍兴 鲁迅'] },
  { id: 'hengdian', name: '横店影视城', city: '金华市', tier: 'A', lat: 29.148, lng: 120.315,
    kw: ['横店','Hengdian'] },
  { id: 'jianglangshan', name: '江郎山', city: '衢州市', tier: 'A', lat: 28.535, lng: 118.57,
    kw: ['江郎山','Jianglang Mountain'] },
  { id: 'xiandu', name: '仙都', city: '丽水市', tier: 'A', lat: 28.665, lng: 120.1,
    kw: ['仙都','Xiandu 缙云','鼎湖峰'] },
  { id: 'tianyige', name: '天一阁', city: '宁波市', tier: 'A', lat: 29.873, lng: 121.55,
    kw: ['天一阁','Tianyi Pavilion'] },
  { id: 'dongqianhu', name: '东钱湖', city: '宁波市', tier: 'A', lat: 29.795, lng: 121.665,
    kw: ['东钱湖','Dongqian Lake'] },
  { id: 'longyou_shiku', name: '龙游石窟', city: '衢州市', tier: 'B', lat: 29.15, lng: 119.3,
    kw: ['龙游石窟','Longyou Caves'] },
  { id: 'jiangxinyu', name: '江心屿', city: '温州市', tier: 'B', lat: 28.02, lng: 120.645,
    kw: ['江心屿','Jiangxin Island'] },
  { id: 'dongji', name: '东极岛', city: '舟山市', tier: 'B', lat: 30.195, lng: 122.685,
    kw: ['东极岛','Dongji Islands'] },
  { id: 'shengsi', name: '嵊泗列岛', city: '舟山市', tier: 'B', lat: 30.725, lng: 122.45,
    kw: ['嵊泗','Shengsi Islands'] },
  { id: 'taishun_langqiao', name: '泰顺廊桥', city: '温州市', tier: 'B', lat: 27.59, lng: 119.68,
    kw: ['泰顺廊桥','Taishun covered bridge'] },
  { id: 'shipu', name: '石浦渔港古城', city: '宁波市', tier: 'B', lat: 29.22, lng: 121.79,
    kw: ['石浦','Shipu'] },
  { id: 'anji_zhu', name: '安吉竹海', city: '湖州市', tier: 'B', lat: 30.63, lng: 119.68,
    kw: ['安吉 竹海','Anji bamboo','中国大竹海'] },
  { id: 'kaihua_genfo', name: '根宫佛国', city: '衢州市', tier: 'B', lat: 29.14, lng: 118.41,
    kw: ['根宫佛国','Kaihua root palace'] },
  { id: 'songyang_laojie', name: '松阳老街', city: '丽水市', tier: 'B', lat: 28.45, lng: 119.48,
    kw: ['松阳老街','Songyang'] },
  { id: 'baizhangji', name: '百丈漈', city: '温州市', tier: 'B', lat: 27.77, lng: 119.9,
    kw: ['百丈漈','Baizhangji'] },
  { id: 'hemudu', name: '河姆渡遗址', city: '宁波市', tier: 'B', lat: 29.98, lng: 121.34,
    kw: ['河姆渡','Hemudu'] },
  { id: 'shitang', name: '石塘渔村', city: '台州市', tier: 'B', lat: 28.28, lng: 121.62,
    kw: ['石塘 温岭','Shitang Wenling'] },
  { id: 'qingyuan_langqiao', name: '庆元廊桥', city: '丽水市', tier: 'B', lat: 27.62, lng: 119.06,
    kw: ['庆元廊桥','Qingyuan covered bridge'] },
];

// 自动导览路线：以合肥为起点的全省环线
export const TOUR_ORDER = [
  'hemudu', 'tianyige', 'dongqianhu', 'putuo', 'shengsi', 'dongji', 'shipu', 'jiangxinyu',
  'taishun_langqiao', 'qingyuan_langqiao', 'songyang_laojie', 'xiandu', 'baizhangji', 'nanxijiang', 'yandang', 'shenxianju',
  'tiantai', 'shitang', 'hengdian', 'jianglangshan', 'longyou_shiku', 'kaihua_genfo', 'anji_zhu', 'mogan',
  'nanxun', 'xitang', 'wuzhen', 'luxun_guli', 'lingyin', 'xihu', 'qiandao'
];

export const TIER_META = {
  S: { label: '王牌', desc: '世界级名片，必去', color: '#ffc24b', height: 1.0 },
  A: { label: '经典', desc: '国家级名胜，值得专程', color: '#35e0c2', height: 0.62 },
  B: { label: '宝藏', desc: '人少景美，高性价比', color: '#b28dff', height: 0.38 }
};
