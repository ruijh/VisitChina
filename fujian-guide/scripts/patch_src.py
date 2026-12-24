# -*- coding: utf-8 -*-
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def patch(rel, pairs, append=None):
    p = os.path.join(ROOT, rel); s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        if a not in s: raise SystemExit('NOT FOUND in ' + rel + ': ' + a[:90])
        s = s.replace(a, b)
    if append: s += append
    open(p, 'w', encoding='utf-8', newline='').write(s)
    print('patched', rel, len(s))
# ---- geo.js
patch('src/geo.js', [("export const CENTER = { lng: 120.3, lat: 29.3 };", "export const CENTER = { lng: 118.25, lat: 25.95 }; // 福建 bbox 115.6-120.9E, 23.2-28.7N 的中心")])
# ---- main.js
patch('src/main.js', [("const DATA = window.__ZHEJIANG_DATA__;", "const DATA = window.__FUJIAN_DATA__;"), ("window.__zhejiangMap = {", "window.__fujianMap = {")])
# ---- index.template.html
html_pairs = [
 ("<meta name=\"description\" content=\"浙江 3D 旅行导览地图：20 个真实景点、真实地形起伏、真实水系、实景照片与游玩提示，支持平移缩放与自动导览。\">", "<meta name=\"description\" content=\"福建 3D 旅行导览地图：20 个真实景点、真实高程地形、真实水系与山峰地名、实景照片（逐张标注作者/来源/许可）与游玩提示。票价与开放信息以官方当日公告为准。\">"),
 ("<title>浙江 · 3D 旅行导览地图</title>", "<title>福建 · 3D 旅行导览地图</title>"),
 ("aria-label=\"浙江 3D 景点地图\"", "aria-label=\"福建 3D 景点地图\""),
 ("<h1><em>浙江</em>3D 旅行导览</h1>", "<h1><em>福建</em>3D 旅行导览</h1>"),
 ("<div id=\"credits\"></div>", "<div id=\"disclaimer\"><b>许可与免责声明</b>：照片作者、来源与许可见单站图注，逐张核验仅表示画面/地点/元数据一致，不等于商业或公开分发授权；标注“未确认开放许可”的照片，公开再利用前须获得权利人许可。票价、开放时间、预约与交通为参考资料，<u>以官方当日公告为准</u>；代表点为 WGS84 近似位置，不作为导航入口。</div>\n  <div id=\"credits\"></div>"),
 ("window.__ZHEJIANG_DATA__ = /*__DATA__*/;", "window.__FUJIAN_DATA__ = /*__DATA__*/;")
]
patch('src/index.template.html', html_pairs)
# ---- ui.js
ui_pairs = [
 ("    detail.innerHTML = `\n      <figure class=\"photo\" style=\"--c:${t.color}\">", "    const licWarn = !!(ph && (ph.licenseWarning || ph.usageConfirmed === false));\n    const licLine = licWarn ? '授权：未确认开放许可 / 公开再利用前须获得权利人许可' : (ph && ph.license ? '授权：' + esc(ph.license) + '（开放许可）' : '授权：见来源页');\n    detail.innerHTML = `\n      <figure class=\"photo\" style=\"--c:${t.color}\">"),
 ("${ph.license ? ' · 授权：' + esc(ph.license) : ''}${ph.page", " · ${licLine}${ph.page"),
 ("        ${[a.coordSource, a.coordNotes || a.coordAccuracy].filter(Boolean).length ? `<p class=\"level\">定位：", "        ${a.objectKind ? `<p class=\"level\">代表点类型：${esc(a.objectKind)}</p>` : ''}\n        ${[a.coordSource, a.coordNotes || a.coordAccuracy].filter(Boolean).length ? `<p class=\"level\">定位："),
 ("      ${(a.sources || []).length ? `<p class=\"srcs\">资料来源：", "      ${rows.length ? `<p class=\"prac-note\">注：以上票价、开放时间、预约与交通均为参考资料，动态信息以官方当日公告为准；代表点不作为导航入口。</p>` : ''}\n      <div class=\"sec notice\"><h3>许可与信息提示</h3><ul><li>${licWarn ? '照片授权：未确认开放许可 / 公开再利用前须获得权利人许可。' : '照片授权：' + esc(ph && ph.license ? ph.license : '见来源页') + '（已确认开放许可）；公开再利用请遵守署名、相同方式共享等条款。'}</li><li>照片 checked 仅表示画面、地点与元数据核验已完成，不等于商业或公开分发授权。</li><li>动态票价、开放时间、预约与交通以官方当日公告为准；WGS84 代表点不宣称精确入口或米级导航。</li></ul></div>\n      ${(a.sources || []).length ? `<p class=\"srcs\">资料来源："),
 ("  $('#credits').textContent = [\n    cr.boundary && `边界：${cr.boundary}`,", "  $('#credits').textContent = [\n    '许可与免责：照片逐张标注作者/来源/许可；未确认开放许可者须获权利人许可方可公开再利用；票价/时间/预约/交通以官方当日公告为准',\n    cr.boundary && `边界：${cr.boundary}`,")
]
patch('src/ui.js', ui_pairs)
css_add = '''
/* ---------------- 福建版：许可警示与免责声明 ---------------- */
#disclaimer {
  position: absolute; left: 16px; bottom: 52px; z-index: 6; max-width: min(520px, calc(100vw - 32px));
  padding: 7px 11px; border-radius: 9px; font-size: 10.5px; line-height: 1.55;
  color: #cfe2ec; background: rgba(7, 16, 26, 0.78); border: 1px solid rgba(150, 200, 220, 0.18);
  pointer-events: none;
}
#disclaimer b { color: var(--gold); font-weight: 600; }
#disclaimer u { color: #ffd98a; text-decoration: none; border-bottom: 1px dashed rgba(255, 217, 138, 0.6); }
.lic-warn { color: #ffb4a2; }
.prac-note { margin: 6px 0 0; font-size: 11px; line-height: 1.55; color: var(--dim); }
.sec.notice { margin-top: 12px; padding: 9px 11px; border-radius: 9px; background: rgba(255, 194, 75, 0.07); border: 1px solid rgba(255, 194, 75, 0.22); }
.sec.notice h3 { color: var(--gold); }
.sec.notice li { color: #d8c9a6; font-size: 12px; }
@media (max-width: 860px) {
  #disclaimer { display: none; }
}
'''
patch('src/style.css', [], append=css_add)