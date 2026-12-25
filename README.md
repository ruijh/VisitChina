# VisitChina

以省份为单元的交互式 3D 中国旅行导览项目。各地图将真实地形、景点信息、实景照片与自动导览整合为可独立运行的 HTML 页面，支持旋转、缩放、图层切换、景点选择和逐站导览。

## 项目结构

- `*-guide/`：各省级行政区的独立导览模块，包含页面模板、地图交互、数据处理脚本和整理后的素材。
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

中文目的地首页：[https://ruijh.github.io/VisitChina/](https://ruijh.github.io/VisitChina/)。当前提供 16 个真实省级三维导览，另外 9 个待完善省份不会显示虚假入口。

`.github/workflows/pages.yml` 使用 GitHub 官方 Actions 和 OIDC，将已验收的 `public/` 静态目录发布到项目 Pages 子路径 `/VisitChina/`。工作流不包含 PAT，也不需要把个人令牌保存到仓库 Secrets。首次启用 Pages 时，在仓库 Settings → Pages 中选择 **GitHub Actions** 作为来源。启用后，推送 `public/**` 或工作流变更会触发部署，也可在 Actions 手动运行。

线上发布的是已构建的静态文件；不是实时导航或旅游票务服务。

### 本地组装与检查

各省导览的地理与照片处理流程及依赖并不完全相同。先按照各模块自己的说明准备输入数据并构建 `*-guide/dist/*.html`，以及发布脚本读取的已有照片和署名资料，再执行：

```powershell
npm ci
npm run site:assemble
npm run site:check
npm run site:serve
```

发布脚本 `tools/publish-site.mjs` 只把这些真实单文件导览复制到 `public/guide/`，添加统一返回导航；不会修改原地图业务逻辑，也不把科研缓存、原始 OSM 数据、开发截图或凭据放入站点。照片生成需要 Sharp。被本仓库忽略的 `*-guide/build/` 是历史图片元数据等输入，重新克隆后需要按各模块流程重新准备，不能把线上 Actions 误认为原始地理数据的重建流程。

另开终端，按 GitHub Pages 的 `/VisitChina/` 路径进行浏览器冒烟检查：

```powershell
npx playwright install chromium
npm run site:check:browser
# 验收时关闭本地服务；VISIT_BASE 与 GUIDES 环境变量可用于线上抽查
```

浏览器检查默认覆盖首页筛选及 16 个导览的启动、Canvas、加载状态和返回导航，并对带 `#btn-next` 的页面点击下一步；它不代表所有交互或浏览器兼容性已经穷尽验证。截图仅在设置 `VISIT_SCREENSHOT_DIR` 时写入，目录不要提交。

### 同步原仓库中已生成的导览

`npm run site:sync:dist` 会从当前项目的父目录取十省已经生成的 `dist/*-3d-travel-map.html`，而不是重新生成不完整源码或研究数据。此命令主要用于此次已验收更新；目录结构变化时应先调整同步工具。

通过 `SYNC_GUIDES` 指定同步与新版专项验收的省份（英文逗号分隔）。浙江等未列入默认范围的省份不被改写。先启动本地服务，然后运行 `npm run site:check:updated`；该工具覆盖对应模块的新增搜索、来源折叠、移动端工具与无页面溢出的专项检查。

## 数据与发布说明

- 项目包含 OpenStreetMap 等地理来源、公开网络来源及整理后的景点与图像数据。使用、修改和再分发时，请同时遵循各数据的原始许可和署名要求。
- 构建脚本从 `data/` 与 `build/` 读取数据；不同模块的完整输入处理流程可能依赖外部地理数据源。
- 体积较大的 OSM 原始文件、研究缓存、验证截图、Python/Node.js 依赖以及构建输出已通过 `.gitignore` 排除，请使用相应处理脚本或数据源重新获取、生成。
- 请不要将 PAT、API Key 或其他凭据提交到仓库。

## 开源许可

项目源码采用 [MIT License](LICENSE)。第三方库、地理数据、照片及其元数据仍归各自权利人所有，适用各自的许可，不因本仓库的 MIT 许可而改变。

## 贡献

欢迎通过 Issue 或 Pull Request 改进省级地图、修正景点资料、完善构建说明或优化交互。请保持各模块可独立构建，并说明资料与图片的来源。
