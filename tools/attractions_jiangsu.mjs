// 江苏 3D 旅游导览地图 —— 景点主配置
// tier: S=王牌（世界级/头部 5A） A=经典（5A/知名 4A） B=宝藏（小众高性价比）
// lat/lng 为初始值，最终以 data/facts_*.json 中核实后的坐标为准
// tier: S=王牌（世界级/头部 5A） A=经典（5A/知名 4A） B=宝藏（小众高性价比）
// lat/lng 为初始值，最终以 data/facts_*.json 中核实后的坐标为准
// tier: S=王牌（世界级/头部 5A） A=经典（5A/知名 4A） B=宝藏（小众高性价比）
// lat/lng 为初始值，最终以 data/facts_*.json 中核实后的坐标为准
export const ATTRACTIONS = [
  { id: 'zhongshanling', name: '中山陵', city: '南京市', tier: 'S', lat: 32.06, lng: 118.848,
    kw: ['中山陵', 'Sun Yat-sen Mausoleum'] },
  { id: 'mingxiaoling', name: '明孝陵', city: '南京市', tier: 'S', lat: 32.058, lng: 118.83,
    kw: ['明孝陵', 'Ming Xiaoling Mausoleum'] },
  { id: 'fuzimiao', name: '夫子庙 · 秦淮河', city: '南京市', tier: 'S', lat: 32.02, lng: 118.788,
    kw: ['夫子庙', 'Confucius Temple Nanjing', '秦淮河'] },
  { id: 'zhuozhengyuan', name: '拙政园', city: '苏州市', tier: 'S', lat: 31.323, lng: 120.628,
    kw: ['拙政园', 'Humble Administrator Garden'] },
  { id: 'zhouzhuang', name: '周庄古镇', city: '苏州市', tier: 'S', lat: 31.114, lng: 120.848,
    kw: ['周庄', 'Zhouzhuang'] },
  { id: 'taihu', name: '鼋头渚 · 太湖', city: '无锡市', tier: 'S', lat: 31.52, lng: 120.223,
    kw: ['鼋头渚', 'Yuantouzhu', '太湖'] },
  { id: 'shouxihu', name: '瘦西湖', city: '扬州市', tier: 'S', lat: 32.412, lng: 119.428,
    kw: ['瘦西湖', 'Slender West Lake'] },
  { id: 'su_dongpo', name: '苏州博物馆', city: '苏州市', tier: 'A', lat: 31.318, lng: 120.622,
    kw: ['苏州博物馆', 'Suzhou Museum'] },
  { id: 'liuyuan', name: '留园', city: '苏州市', tier: 'A', lat: 31.322, lng: 120.597,
    kw: ['留园', 'Lingering Garden'] },
  { id: 'tongli', name: '同里古镇', city: '苏州市', tier: 'A', lat: 31.156, lng: 120.712,
    kw: ['同里', 'Tongli'] },
  { id: 'zhonghua_men', name: '中华门 · 明城墙', city: '南京市', tier: 'A', lat: 32.006, lng: 118.778,
    kw: ['中华门', 'Zhonghua Gate Nanjing', '明城墙'] },
  { id: 'jimingsi', name: '鸡鸣寺', city: '南京市', tier: 'A', lat: 32.061, lng: 118.796,
    kw: ['鸡鸣寺', 'Jiming Temple'] },
  { id: 'xuanwuhu', name: '玄武湖', city: '南京市', tier: 'A', lat: 32.073, lng: 118.797,
    kw: ['玄武湖', 'Xuanwu Lake'] },
  { id: 'yixing_dong', name: '宜兴善卷洞', city: '无锡市', tier: 'A', lat: 31.3, lng: 119.72,
    kw: ['善卷洞', 'Shanjuan Cave'] },
  { id: 'ling_shan', name: '灵山大佛', city: '无锡市', tier: 'A', lat: 31.43, lng: 120.093,
    kw: ['灵山大佛', 'Lingshan Grand Buddha'] },
  { id: 'huai_an_fu', name: '淮安府署 · 河下古镇', city: '淮安市', tier: 'A', lat: 33.502, lng: 119.146,
    kw: ['淮安府署', '河下古镇', 'Huai\'an'] },
  { id: 'jinshan', name: '金山寺', city: '镇江市', tier: 'A', lat: 32.213, lng: 119.417,
    kw: ['金山寺', 'Jinshan Temple Zhenjiang'] },
  { id: 'xijindu', name: '西津渡古街', city: '镇江市', tier: 'A', lat: 32.216, lng: 119.454,
    kw: ['西津渡', 'Xijindu'] },
  { id: 'lian_yungang', name: '花果山', city: '连云港市', tier: 'A', lat: 34.65, lng: 119.28,
    kw: ['花果山', 'Huaguoshan Lianyungang'] },
  { id: 'qinhuai_lanjing', name: '南京博物院', city: '南京市', tier: 'A', lat: 32.043, lng: 118.822,
    kw: ['南京博物院', 'Nanjing Museum'] },
  { id: 'yangzhou_geyuan', name: '个园', city: '扬州市', tier: 'B', lat: 32.4, lng: 119.43,
    kw: ['个园', 'Ge Garden Yangzhou'] },
  { id: 'daming_si', name: '大明寺', city: '扬州市', tier: 'B', lat: 32.423, lng: 119.419,
    kw: ['大明寺', 'Daming Temple'] },
  { id: 'zhazhen', name: '镇江焦山', city: '镇江市', tier: 'B', lat: 32.23, lng: 119.473,
    kw: ['焦山', 'Jiaoshan Zhenjiang'] },
  { id: 'wanjian', name: '甪直古镇', city: '苏州市', tier: 'B', lat: 31.257, lng: 120.87,
    kw: ['甪直', 'Luzhi'] },
  { id: 'wuzhong', name: '洞庭东山', city: '苏州市', tier: 'B', lat: 31.1, lng: 120.45,
    kw: ['东山', 'Dongshan Suzhou', '洞庭东山'] },
  { id: 'yanzhi', name: '高邮盂城驿 · 文游台', city: '扬州市', tier: 'B', lat: 32.782, lng: 119.446,
    kw: ['盂城驿', '文游台', '高邮'] },
  { id: 'hanshan', name: '寒山寺', city: '苏州市', tier: 'B', lat: 31.312, lng: 120.565,
    kw: ['寒山寺', 'Hanshan Temple'] },
  { id: 'nantong_museum', name: '南通博物苑', city: '南通市', tier: 'B', lat: 31.98, lng: 120.885,
    kw: ['南通博物苑', 'Nantong Museum'] },
  { id: 'skd', name: '侵华日军南京大屠杀遇难同胞纪念馆', city: '南京市', tier: 'B', lat: 32.035, lng: 118.743,
    kw: ['南京大屠杀纪念馆', 'Nanjing Massacre Memorial'] },
  { id: 'huai_river', name: '中国大运河博物馆', city: '扬州市', tier: 'B', lat: 32.38, lng: 119.42,
    kw: ['扬州大运河博物馆', 'Grand Canal Museum Yangzhou'] },
  { id: 'zhanyuan', name: '瞻园', city: '南京市', tier: 'B', lat: 32.017, lng: 118.782,
    kw: ['瞻园', 'Zhanyuan'] },
];

// 自动导览路线：以合肥为起点的全省环线
export const TOUR_ORDER = [
  'nantong_museum', 'lian_yungang', 'huai_an_fu', 'yangzhou_geyuan', 'daming_si', 'yanzhi', 'huai_river', 'shouxihu',
  'jinshan', 'xijindu', 'zhazhen', 'zhongshanling', 'mingxiaoling', 'skd', 'zhonghua_men', 'jimingsi',
  'xuanwuhu', 'fuzimiao', 'qinhuai_lanjing', 'zhanyuan', 'taihu', 'yixing_dong', 'ling_shan', 'zhouzhuang',
  'tongli', 'wuzhong', 'wanjian', 'zhuozhengyuan', 'liuyuan', 'su_dongpo', 'hanshan'
];

export const TIER_META = {
  S: { label: '王牌', desc: '世界级名片，必去', color: '#ffc24b', height: 1.0 },
  A: { label: '经典', desc: '国家级名胜，值得专程', color: '#35e0c2', height: 0.62 },
  B: { label: '宝藏', desc: '人少景美，高性价比', color: '#b28dff', height: 0.38 }
};
