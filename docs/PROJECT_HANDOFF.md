# MERIDIAN 经纬 · 项目交接说明

> 供课程报告撰写者或接手项目的 AI 阅读。本文描述当前代码和已有验证记录，不代表本次重新启动服务或重新运行测试。所有行情是固定 Mock 演示数据，不是实时行情。

## 1. 项目是什么

MERIDIAN 是一套股票行情演示工作台，采用 Vue 3 + Vite + TypeScript 前端和 Flask REST 后端。用户可搜索股票代码、中文名称或拼音，查看由 Flask 返回的模拟报价、走势图/K 线、成交量和八项盘口指标。项目优先目标是实际跑通“输入标的 → HTTP 请求 Flask → 返回 JSON → 页面展示”的分离式全链路。

**当前状态：** Phase 0、1、2、3 已完成；Phase 4 的本地生产适配、WSGI 入口和部署手册已完成，但教师服务器的实际上传/公网验收尚未做；GitHub 远程仓库链接以及 Phase 5 一页学术报告尚未完成。工作区虽已 `git init`，但盘点时 `git status` 显示项目文件尚未提交，`git remote -v` 没有远程地址，因此目前不能提供 GitHub 仓库链接。不要将本地仓库误称为已发布仓库。

## 2. 图片中课程要求的完成情况

| 要求 | 当前实现 | 状态与边界 |
| --- | --- | --- |
| 1. 输入股票代码 → 后端接收 → 返回数据 → 前端展示 | Vue 页面使用 Axios 请求 Flask `/api/v1`；报价和历史数据来自后端 JSON。选股时将报价与历史作为同一轮结果提交。 | **已实现。** 浏览器历史记录验证过默认 SZ399001 与 AAPL、NVDA、00700.HK 查询请求，均向 Flask 发起并返回 200。 |
| 2. 项目可启动访问，前后端通信无错；允许 Mock | 前后端可独立启动；Flask CORS 白名单支持 5173/5174 本地 origin；Mock 引擎为确定性生成。 | **已实现且有历史实测。** Chrome 联调时六个预设、默认报价、图表、指标可加载；API 请求 200、Console 应用错误为 0。CORS 曾因旧 Flask 进程未替换产生问题，后通过停止旧监听进程并显式传入白名单修复。当前服务是否运行取决于用户本地 VS Code，不应据历史记录推断仍在运行。 |
| 3. 自由发挥：UI、暗黑金融风、云端部署 | 深石墨背景、深海蓝顶栏、双区域布局；面积图/K 线、涨跌配色、移动端布局和微交互。 | **UI 已完成；部署未完成。** 项目采用后续 MERIDIAN 规范中的 `#123B5D` / `#20252B` / `#C9D3DA` 和双区域工作台，不采用案例 HTML 的纯黑单列方案。框架不限，所以使用 Vue + Flask 符合课程底线。 |
| 4. 代码仓库链接 + 部署后的在线链接 | 存在本地单仓库工程。 | **未完成。** 无 GitHub remote/commit 交付链，也未部署 Vercel/Render；不得编造仓库或在线 URL。 |
| 一页学术报告：引言、方法、实验、结论，推荐 LaTeX | 项目文档和阶段测试记录可作报告证据。 | **正式报告未完成。** 第 7 节给出一页报告建议结构和可用的真实结果。 |

### 与教师案例 HTML 的关系

教师案例的重点是轻量行情产品、Mock 先行、四个 REST 接口、报价/图表/盘口及后续部署。案例中的 React + FastAPI、纯黑单列、示例行情样式属于案例建议；当前项目依据随后提供的 MERIDIAN 专项规范与自由框架文字，采用 Vue + Flask、深海蓝石墨色和双区域工作台。教师案例本身明确留有可自由选框架的空间。项目没有接入案例提及的真实行情源、数据库、API Key 或额外业务。

## 3. 已实现功能

- **搜索：** 固定六标的代码、中文名称、拼音全拼和拼音首字母匹配；输入防抖、联想、上下键选择、Enter 确认、Esc 收起。合法未知代码仍可查询，并明确显示为模拟标的。
- **预设标的：** SZ399001、SH000001、AAPL、NVDA、TSLA、00700.HK；默认深证成指。
- **报价/盘口：** 名称、代码、市场/交易所、价格、涨跌额/幅、Mock 标记和数据时间；八项指标为今开、昨收、最高、最低、成交量、成交额、市盈率、总市值。
- **图表：** Lightweight Charts 面积走势、K 线、独立成交量 pane、分时/1D、5D、1M、1Y；十字光标读 OHLC/成交量；支持缩放、拖动和 ResizeObserver 尺寸更新。TradingView 署名显示为页脚文字链接，不在图内显示标志。
- **状态/交互：** 真实请求加载骨架、失败提示与重试；AbortController/请求版本避免过期响应覆盖新选择；A 股与国际红绿配色；周期指示器、选中态、搜索联想和配色开关的克制过渡；支持 `prefers-reduced-motion`。
- **响应式：** 桌面左侧关注列表 + 右侧工作区；移动端关注列表局部横向滚动、指标两列、页面无横向溢出（历史实测 320/390/768/1440 宽度）。

## 4. 目录与技术结构

```text
D:\zuoye\
├── frontend/                         Vue 3 + Vite + TS + Tailwind + Axios
│   └── src/
│       ├── App.vue                   搜索、预设、请求状态、报价和指标工作台
│       ├── components/StockChart.vue Lightweight Charts 生命周期和绘图
│       ├── api.ts                    Axios quote/history/search API service
│       ├── types.ts                  Quote / SymbolInfo / StockHistory 类型
│       └── style.css                 设计 Token、响应式布局、状态和微动效
├── backend/
│   ├── app.py                        Flask app factory、CORS 和错误处理
│   ├── api/routes.py                 health/search/quote/history 路由
│   ├── services/mock_market.py       六标的、拼音搜索、确定性 OHLCV Mock
│   ├── tests/test_api.py             API/CORS/数据一致性/拼音测试
│   └── requirements.txt
├── docs/
│   ├── MERIDIAN_dev_requirement.html 项目专属需求规范
│   ├── API.md                        REST 字段与数据口径
│   ├── PHASE1_VALIDATION.md          Phase 0/1 记录
│   ├── PHASE2_VALIDATION.md          Phase 2 与 CORS 复核记录
│   ├── PHASE3_VALIDATION.md          Phase 3 视觉/动效/浏览器记录
│   └── PROJECT_HANDOFF.md            本交接文档
└── README.md                         启动入口和常用命令
```

### 请求链路

```text
Vue App / StockChart
  → frontend/src/api.ts (Axios + VITE_API_BASE_URL)
  → http://127.0.0.1:5000/api/v1
  → Flask Blueprint (backend/api/routes.py)
  → MockMarketService (backend/services/mock_market.py)
  → JSON 返回 Vue 响应式状态
```

### API 一览

- `GET /api/v1/health`：服务状态、数据源和时间。
- `GET /api/v1/stocks/search?q=...`：预设列表/代码、中文名、拼音搜索；空 q 返回六个预设。
- `GET /api/v1/stocks/{symbol}/quote`：报价及八项指标。
- `GET /api/v1/stocks/{symbol}/history?range=1D|5D|1M|1Y`：OHLCV 时间序列。

Quote 与 history 使用同一确定性 Mock 序列和锚定时间。稳定 SHA-256 种子避免 Python hash 随进程变化；价格与 OHLC 校验由测试覆盖。数据锚点为 2025-01-02，用于演示，并非当前市场时间。

## 5. 本地启动（用户在 VS Code 自行启动）

后续接手 AI 不要擅自占用或终止用户的 5173/5174/5000 服务。用户可按以下命令启动。

**终端 A：Flask 后端**

```powershell
cd D:\zuoye\backend
python -m pip install -r requirements.txt
$env:DATA_SOURCE = "mock"
$env:CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"
flask --app app run --host 127.0.0.1 --port 5000
```

**终端 B：Vue 前端**

```powershell
cd D:\zuoye\frontend
npm ci
npm run dev
```

Vite 默认端口若被占用会尝试其他端口；若不是 5173/5174，需要把实际浏览器 origin 加入 `CORS_ORIGINS` 后重启 Flask。前端 API 根地址在 `frontend/.env.example`，默认 `http://127.0.0.1:5000`，Axios 再拼 `/api/v1`。

## 6. 已有测试证据（不要伪装成这次重新运行）

以最近一次相关代码改动后的工具输出为准：

- 拼音搜索更新后，`backend`：`python -m pytest -q` → **26 passed**。
- 同一轮前端：`npm run build`（含 `vue-tsc -b`）→ **通过**。
- Phase 3 另一次记录：后端 **19 passed**、前端构建通过；Chrome Headless 检查搜索、联想键盘导航、六标的切换、周期、图表类型、配色、断网重试及多个视口，Console errors/未处理异常为 0。
- CORS 实测记录：在重启实际 Flask 监听进程并设定 origins 后，5174 对 search/quote/history OPTIONS 与 GET 返回 200，带正确 Allow-Origin。

以上是历史运行结果。本交接文档编写时没有重新启动服务或运行测试。若课程报告需要“实验日期/环境”，应以实际重新测试的时间和机器环境记录，不能照抄旧日期冒充最新实验。

## 7. 下一步：一页学术报告写作指南

课程要求报告采用论文式结构：**引言、方法、实验、结论**。建议用 LaTeX 单页排版，重点写“实际实现了什么以及如何验证”，而不是产品愿景或计划。当前工程没有正式报告文件，GitHub 与部署 URL 也不存在。

### 引言

交代课程任务是通过 Vibe Coding 搭建能运行的前后端分离 Web 项目，核心闭环为股票代码输入、Flask 返回行情 JSON、Vue 呈现结果。说明 MERIDIAN 选取股票行情工作台作为案例，所有数据为 Mock，非投资或实时行情。

### 方法

描述 Vue 3 + Vite + TypeScript + Axios + Lightweight Charts 前端，以及 Flask + Flask-CORS 后端。按真实调用链说明 Router → MockMarketService → JSON；概述四个 API、稳定 SHA-256 种子、默认 SZ399001、搜索和图表。说明视觉采用深海蓝/石墨灰设计 Token，界面包括六标的侧栏、报价、图表、八项指标。不要写成 React/FastAPI，也不要声称接入 AKShare/yfinance、数据库或真实行情。

### 实验

只报告可复验的命令和观察结果。可引用测试：后端 26 passed、前端 `npm run build` 通过；浏览器验证可写默认 SZ399001、AAPL/NVDA/00700.HK 查询、四周期/面积-K线切换、拼音搜索、断网后重试、320/390/768/1440px 响应式检查。若提交报告时要给当前实验数据，请重新运行测试并记录日期、OS/Python/Node 版本；不要编造响应耗时、性能提升、统计显著性或部署访问数据。旧 CORS 进程问题可以作为一次调试案例，但要注明是旧 Flask 进程仍占用端口导致配置未生效，之后重启并以带 Origin 请求验证。

### 结论

总结课程硬性链路和工作台核心功能已完成；局限是行情为固定日期的模拟数据、交易日历并非交易所完整日历、尚未线上部署、没有真实 GitHub 交付链接和正式报告。下一阶段工作应是创建/提交远程仓库、部署后验证公网 API/CORS，再补齐真实链接和实验记录。不得把未来计划写成已完成。

### 报告交付前必核对

1. 重新运行后端测试和前端生产构建，粘贴真实结果。
2. 若报告声称浏览器在线联调，确认当时 Network 请求实际指向 Flask、状态码为 200。
3. 教师服务器尚未实际部署前，明确写“未部署”并省略公网链接；不要填占位假 URL。
4. 将 Mock 非实时、固定锚点和研究局限写入结论。
5. 控制为一页，含题目/作者信息（按课程要求）、四个小节和必要参考，不把本说明文档直接当课程报告提交。

## 8. 尚未完成与接手原则

- **未完成：** GitHub 远程仓库创建/提交、教师服务器实际上传与公网访问/后台持续运行验收、一页 LaTeX 报告。旧计划中的 Render/Vercel 不再适用，当前服务器目标为教师指定 Linux 主机。
- **范围限制：** 不接真实行情，不加用户系统、数据库、新闻、AI 预测或其他特色功能；不改既有 REST 契约。
- **本地协作：** 用户自己在 VS Code 管理本地服务；后续 AI 默认仅做静态代码工作，只有用户明确要求时才启动服务，并避免终止用户进程。
- **需求优先级：** 教师案例的通用建议与后续 MERIDIAN 专属需求有冲突时，遵循更具体的项目规范；用户新指示可更新尚未实施的范围。
- **证据原则：** 报告和交付说明区分“代码存在”“测试通过”“浏览器实测”“云端已发布”四种状态，不能互相替代。
