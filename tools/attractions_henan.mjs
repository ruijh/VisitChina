// 河南 3D 旅游导览地图 —— 景点主配置
// tier: S=王牌（世界级/头部 5A） A=经典（5A/知名 4A） B=宝藏（小众高性价比）
// lat/lng 为初始值，最终以 data/facts_*.json 中核实后的坐标为准
// tier: S=王牌（世界级/头部 5A） A=经典（5A/知名 4A） B=宝藏（小众高性价比）
// lat/lng 为初始值，最终以 data/facts_*.json 中核实后的坐标为准
// tier: S=王牌（世界级/头部 5A） A=经典（5A/知名 4A） B=宝藏（小众高性价比）
// lat/lng 为初始值，最终以 data/facts_*.json 中核实后的坐标为准
export const ATTRACTIONS = [
  { id: 'shaolin', name: '少林寺', city: '郑州市', tier: 'S', lat: 34.5078, lng: 112.9345,
    kw: ['少林寺', 'Shaolin Temple'] },
  { id: 'longmen', name: '龙门石窟', city: '洛阳市', tier: 'S', lat: 34.555, lng: 112.47,
    kw: ['龙门石窟', 'Longmen Grottoes'] },
  { id: 'yuntai', name: '云台山', city: '焦作市', tier: 'S', lat: 35.42, lng: 113.4,
    kw: ['云台山', 'Yuntai Mountain'] },
  { id: 'qingmingshanghe', name: '清明上河园', city: '开封市', tier: 'S', lat: 34.808, lng: 114.327,
    kw: ['清明上河园', 'Millennium City Park'] },
  { id: 'kaifeng_fu', name: '开封府', city: '开封市', tier: 'S', lat: 34.785, lng: 114.343,
    kw: ['开封府', 'Kaifeng Prefecture'] },
  { id: 'baima', name: '白马寺', city: '洛阳市', tier: 'S', lat: 34.721, lng: 112.601,
    kw: ['白马寺', 'White Horse Temple'] },
  { id: 'henan_museum', name: '河南博物院', city: '郑州市', tier: 'A', lat: 34.786, lng: 113.666,
    kw: ['河南博物院', 'Henan Museum'] },
  { id: 'songyang_shuyuan', name: '嵩阳书院', city: '郑州市', tier: 'A', lat: 34.485, lng: 113.04,
    kw: ['嵩阳书院', 'Songyang Academy'] },
  { id: 'zhongyue_miao', name: '中岳庙', city: '郑州市', tier: 'A', lat: 34.46, lng: 113.04,
    kw: ['中岳庙', 'Zhongyue Temple'] },
  { id: 'guanlin', name: '关林', city: '洛阳市', tier: 'A', lat: 34.606, lng: 112.474,
    kw: ['关林', 'Guanlin Temple'] },
  { id: 'laojunshan', name: '老君山', city: '洛阳市', tier: 'A', lat: 33.728, lng: 111.628,
    kw: ['老君山', 'Laojun Mountain'] },
  { id: 'baiyunshan', name: '白云山', city: '洛阳市', tier: 'A', lat: 33.68, lng: 111.82,
    kw: ['白云山', 'Baiyun Mountain Henan'] },
  { id: 'yaoshan', name: '尧山', city: '平顶山市', tier: 'A', lat: 33.75, lng: 112.44,
    kw: ['尧山', 'Yaoshan'] },
  { id: 'yin_xu', name: '殷墟', city: '安阳市', tier: 'A', lat: 36.124, lng: 114.316,
    kw: ['殷墟', 'Yinxu'] },
  { id: 'hongqi_qu', name: '红旗渠', city: '安阳市', tier: 'A', lat: 36.127, lng: 113.7,
    kw: ['红旗渠', 'Red Flag Canal'] },
  { id: 'guoliang', name: '郭亮村 · 万仙山', city: '新乡市', tier: 'A', lat: 35.73, lng: 113.61,
    kw: ['郭亮村', 'Wanxian Mountain', 'Guoliang Village'] },
  { id: 'daxiangguo', name: '大相国寺', city: '开封市', tier: 'A', lat: 34.793, lng: 114.348,
    kw: ['大相国寺', 'Daxiangguo Temple'] },
  { id: 'longting', name: '龙亭公园', city: '开封市', tier: 'A', lat: 34.813, lng: 114.343,
    kw: ['龙亭', 'Longting Park'] },
  { id: 'hangu_pass', name: '函谷关', city: '三门峡市', tier: 'A', lat: 34.59, lng: 110.93,
    kw: ['函谷关', 'Hangu Pass'] },
  { id: 'jigongshan', name: '鸡公山', city: '信阳市', tier: 'A', lat: 31.806, lng: 114.065,
    kw: ['鸡公山', 'Jigong Mountain'] },
  { id: 'yingtianmen', name: '隋唐洛阳城 · 应天门', city: '洛阳市', tier: 'B', lat: 34.67, lng: 112.446,
    kw: ['应天门', 'Yingtianmen'] },
  { id: 'mingtang', name: '明堂天堂', city: '洛阳市', tier: 'B', lat: 34.67, lng: 112.44,
    kw: ['明堂天堂', 'Mingtang Luoyang'] },
  { id: 'luoyang_museum', name: '洛阳博物馆', city: '洛阳市', tier: 'B', lat: 34.635, lng: 112.438,
    kw: ['洛阳博物馆', 'Luoyang Museum'] },
  { id: 'nanyang_wuhou', name: '南阳武侯祠', city: '南阳市', tier: 'B', lat: 32.999, lng: 112.532,
    kw: ['南阳武侯祠', 'Nanyang Wuhou Temple'] },
  { id: 'yi_sheng', name: '医圣祠', city: '南阳市', tier: 'B', lat: 33.008, lng: 112.535,
    kw: ['医圣祠', 'Zhang Zhongjing Temple'] },
  { id: 'neixiang_yamen', name: '内乡县衙', city: '南阳市', tier: 'B', lat: 33.043, lng: 111.848,
    kw: ['内乡县衙', 'Neixiang County Government Office'] },
  { id: 'huazhou', name: '花洲书院', city: '南阳市', tier: 'B', lat: 32.67, lng: 112.09,
    kw: ['花洲书院', 'Huazhou Academy'] },
  { id: 'xixia_dinosaurs', name: '西峡恐龙遗迹园', city: '南阳市', tier: 'B', lat: 33.31, lng: 111.47,
    kw: ['西峡恐龙遗迹园', 'Xixia Dinosaur'] },
  { id: 'shenhou', name: '神垕古镇', city: '许昌市', tier: 'B', lat: 34.115, lng: 113.25,
    kw: ['神垕古镇', 'Shenhou'] },
  { id: 'shangqiu_cheng', name: '商丘古城', city: '商丘市', tier: 'B', lat: 34.39, lng: 115.63,
    kw: ['商丘古城', 'Shangqiu Ancient City'] },
  { id: 'mangdangshan', name: '芒砀山', city: '商丘市', tier: 'B', lat: 34.178, lng: 116.52,
    kw: ['芒砀山', 'Mangdang Mountain'] },
];

// 自动导览路线：以合肥为起点的全省环线
export const TOUR_ORDER = [
  'henan_museum', 'zhongyue_miao', 'songyang_shuyuan', 'shaolin', 'baima', 'longmen', 'guanlin', 'yingtianmen',
  'mingtang', 'luoyang_museum', 'laojunshan', 'baiyunshan', 'yaoshan', 'hangu_pass', 'jigongshan', 'mangdangshan',
  'shangqiu_cheng', 'daxiangguo', 'longting', 'qingmingshanghe', 'kaifeng_fu', 'shenhou', 'nanyang_wuhou', 'yi_sheng',
  'neixiang_yamen', 'huazhou', 'xixia_dinosaurs', 'hongqi_qu', 'yin_xu', 'guoliang', 'yuntai'
];

export const TIER_META = {
  S: { label: '王牌', desc: '世界级名片，必去', color: '#ffc24b', height: 1.0 },
  A: { label: '经典', desc: '国家级名胜，值得专程', color: '#35e0c2', height: 0.62 },
  B: { label: '宝藏', desc: '人少景美，高性价比', color: '#b28dff', height: 0.38 }
};
