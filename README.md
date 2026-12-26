# VisitChina

以省份为单元的交互式 3D 中国旅行导览项目。各地图将真实地形、景点信息、实景照片与自动导览整合为可独立运行的 HTML 页面，支持旋转、缩放、图层切换、景点选择和逐站导览。

[浏览 34 张三维地图](https://ruijh.github.io/VisitChina/#destinations)

## 项目结构

- `*-guide/`：已有的独立导览模块，包含页面模板、地图交互、数据处理脚本和整理后的素材。
- `*-map/`：部分省份的独立或早期地图实现，保留供参考。
- `src/`、`scripts/`：共享模板与省份模块生成工具。
- `assets/`：项目中使用的共享素材。

各省份目录是独立项目，完成度与依赖可能不同。`src/` 存放前端代码，`scripts/` 中的构建脚本负责生成单文件地图；各目录的 `package.json` 提供对应命令。

## 构建

准备环境：Node.js（建议使用当前 LTS 版本）和 Python 3。

以湖北模块为例：

```powershell
Set-Location hubei-guide
npm install
npm run build
```

生成的独立 HTML 位于 `hubei-guide/dist/`。其他省份可进入其 `*-guide` 目录，参照对应 `package.json` 的脚本构建。部分全流程构建命令包含 `build:data`，用于重新处理地理数据；只需打包已有数据时，可运行该模块的普通 `build` 命令。

## 创建新省份

仓库提供共享模板复制工具，默认参考 `hubei-guide`，不会复制其他省份的数据、照片和研究缓存：

```powershell
node scripts/build-template.mjs --target=../example-guide --uid=example --name=省名
```

运行前请根据目标省份替换参数，并使用尚未存在的目标目录。

## 在线站点与 GitHub Pages

[打开 VisitChina](https://ruijh.github.io/VisitChina/#destinations) 即可浏览 34 个省级地区的 683 个景点。其中 668 个景点展示影像，另 15 个保留文字和来源。首页支持按地区筛选，也可搜索地名或卡片上的景点。进入地图后，可在顶部切换地区，或在地图中选择日间、夜间、高对比大字和原版界面。

GitHub Pages 使用现成的 `public/` 目录。向 `main` 推送该目录的变更时，`.github/workflows/pages.yml` 会自动部署。每个地区保留 `guide/<地区标识>-guide/` 入口，`index.html` 负责导航，`map.html` 载入正式地图。台湾地图需同时保留同目录的两个 `terrain-*.js` 文件。单独复制其余地区的 `map.html` 即可离线查看。

### 预览已发布的地图

在仓库根目录执行以下命令，打开 [本地首页](http://127.0.0.1:8088/VisitChina/)。

```powershell
npm ci
npm run site:check
npm run site:serve
```

另开终端运行浏览器检查。通过 `GUIDES` 可指定以逗号分隔的地区目录名，通过 `VISIT_BASE` 可指定站点地址。

```powershell
npx playwright install chromium
npm run site:check:browser
```

静态检查会核对入口、封面署名和各地原始成品的 SHA-256 摘要，并在内存中拼回台湾地图的原始文件。浏览器检查涵盖首页筛选、地图加载、站点数、景点切换和夜间界面，还会在 320、390、1366 像素宽度检查可见的地名、景点标注和主要控件是否重叠。横屏检查使用 568×320、667×375、844×390 和 932×430 四种视口，检查主要按钮的中心是否被其他元素遮挡，并在提供“地图工具”的页面展开工具栏复测。

### 更新地图

- `site/regions.json` 记录每张地图的成品路径、景点数、影像数和 SHA-256。仓库内的各地源码和历史构建输入完整度不同。已发布的地图可直接浏览，无需重新处理原始数据。
- 更新首页或导航时，修改 `site/` 下的模板后运行 `npm run site:assemble`。该步骤沿用已核验的地图、`public/images/` 封面和 `public/photo-credits.json` 署名。
- 地图页面的公共布局和标注避让规则在 `site/map-layout.css` 与 `site/map-layout.js` 中维护。横屏样式在 `site/map-landscape.css` 中维护。运行 `npm run site:assemble` 会将它们内嵌至各地的 `map.html`，保留离线使用能力。部分地图按屏宽计算镜头偏移，`tools/guides.mjs` 会在组装时让这些镜头适应横屏侧栏。静态检查会核对内嵌代码、还原镜头计算并校验原始成品。
- 更新地图时，先核对成品、素材许可和来源，更新清单中的摘要和站点统计。将 `VISIT_DIST_ROOT` 指向包含各个 `*-guide/dist/` 目录的文件夹，默认使用仓库的父目录。运行 `npm run site:sync:dist` 进行同步和组装。可通过 `SYNC_GUIDES` 指定部分地区，如 `beijing-guide,shanghai-guide`。同步会在写入前校验全部选中地图的摘要。
- 在本地服务运行时可通过 `npm run site:check:updated` 复核带搜索框、来源说明和移动工具栏的地图。默认覆盖原先更新的十份导览。

### 首页中国地图

[顺山河而行](https://ruijh.github.io/VisitChina/#atlas) 提供 34 个省级地区的直接入口。点击轮廓或地名，或用 Tab 选中后按回车，即可打开当地的三维导览。放大后可拖动地图。搜索和地区筛选会淡化未匹配的区域，所有入口仍可使用。

地图使用 [DataV 全国省级数据](https://geo.datav.aliyun.com/areas_v3/bound/100000_full.json) 和 [Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) 绘制。采用阿尔伯斯等积投影，南海诸岛另附缩略图。地形数据来源见 [Mapzen 署名说明](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)。此图用于旅行导览，界线仅供示意。

常规组装直接使用 `site/atlas-geometry.json` 与 `site/atlas-relief.webp`。地名锚点和引线在 `tools/atlas.mjs` 中维护。启动本地服务后，运行 `npm run site:check:atlas` 可检查五种屏宽的标注、横竖屏下的 34 个触屏入口、缩放、拖动及三种进入方式。

如需重新计算投影和地形，请将上述 GeoJSON 保存为 `.tmp/china.geojson`。将 Mapzen Terrarium 第 5 级瓦片（`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/5/{x}/{y}.png`）保存为 `.tmp/terrain/{x}-{y}.png`，范围为 x=22–27、y=10–13，另含 x=24–27、y=14 和 x=28、y=11。运行 `node tools/prepare-atlas.mjs`，然后执行 `npm run site:assemble`。

## 数据与发布说明

- 项目包含 OpenStreetMap 等地理来源、公开网络来源及整理后的景点与图像数据。使用、修改和再分发时，请同时遵循各数据的原始许可和署名要求。
- 构建脚本从 `data/` 与 `build/` 读取数据；不同模块的完整输入处理流程可能依赖外部地理数据源。
- 体积较大的 OSM 原始文件、研究缓存、验证截图、Python/Node.js 依赖以及各模块的临时构建输出已通过 `.gitignore` 排除，请使用相应处理脚本或数据源重新获取、生成。
- 请不要将 PAT、API Key 或其他凭据提交到仓库。

## 开源许可

项目源码采用 [MIT License](LICENSE)。第三方库、地理数据、照片及其元数据仍归各自权利人所有，适用各自的许可，不因本仓库的 MIT 许可而改变。

## 贡献

欢迎通过 Issue 或 Pull Request 改进省级地图、修正景点资料、完善构建说明或优化交互。请保持各模块可独立构建，并说明资料与图片的来源。
