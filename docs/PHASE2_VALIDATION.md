# Phase 2 实际验证记录

验证日期：2026-11-27（Asia/Shanghai）。所有行情是固定 Mock 数据，不代表验证日的真实市场行情。

## 完成范围

- 已实现 MERIDIAN 桌面行情工作台：品牌导航、代码/名称搜索、模拟行情状态、A 股/国际涨跌配色、Flask 搜索 API 驱动的六个预设关注标的、报价、图表和八项指标。
- 默认选中 `SZ399001`，周期默认 `1M`。图表支持面积走势、K 线、独立成交量 pane、分时/1D、5D、1M、1Y、十字光标 OHLC/成交量读数、鼠标/触摸缩放和拖动。TradingView 署名以页面底部文字链接显示。
- 股票请求将报价与历史作为同一轮结果提交；切股、切周期都中止/忽略旧请求。快速切换不会让旧结果覆盖当前标的。
- 加载超过 150ms 后展示骨架屏；请求失败展示错误与重试；Mock 和非实时说明持续可见。
- 移动端自选标的横向局部滚动，指标变为两列；页面没有横向溢出。

## 实际运行及测试

- 后端：`python -m pytest -q` → **14 passed**。
- 前端：`npm run build`（包含 `vue-tsc -b` 类型检查）→ **通过**。
- 依赖审计：`npm audit --audit-level=moderate` → **0 vulnerabilities**。
- Flask `GET /api/v1/health` 返回 200；前端 `http://127.0.0.1:5173/` 返回 200。
- Chrome Headless + DevTools 实测默认深证成指、键盘搜索联想 `nv` 后按 ArrowDown/Enter 选择 NVDA、切换六个预设标的、四种周期、面积/K 线及两种配色。请求均走现有 Flask API，成功响应为 HTTP 200。
- 十字光标悬停实测读数随时间点更新，包含 OHLC 与成交量；面积/K 线切换不会创建额外图表实例，图表 resize/切股后维持单个 chart 容器。
- 断网状态实测显示错误而不伪造成功；恢复连接后点重试，AAPL 报价正常恢复。延迟网络下快速切换 NVDA→TSLA，最终报价与选中态都为 TSLA。
- 视口 1440px、390px、320px 检查：页面 `scrollWidth` 等于视口宽度；移动端自选栏可在自身容器内滚动。检查期间浏览器未出现未处理异常或 Console error。

## Emil Skills 原则落实

- `emil-design-eng`：优先靠明度与 1px 分割线组织信息；金融数据等宽对齐；功能按钮带 focus-visible 和按压反馈；避免装饰性动效。
- `animate`：只为按压确认提供 `scale(0.97)`；用 CSS 状态过渡；骨架与 spinner 只在加载时出现，并遵循规范的周期与缓动 token。
- `find-animation-opportunities`：拒绝给高频标的选择、键盘搜索、报价更新、图表线/十字光标增加位移动画；这些数据需要立即、准确地阅读。
- `review-animations`：已核对无 `transition: all`、无图表数据插值、悬停样式只在 fine pointer 启用；减少动态效果下骨架与 spinner 静止。Phase 2 保持克制，滑动周期选中指示等 Phase 3 精修尚未实现。

## 未完成

Phase 3 微交互精修（例如周期滑动指示器及更细的状态反馈）、Phase 4 云端部署、Phase 5 课程报告均未执行。当前接口仍为 Mock 数据；本阶段未改动 Flask API 契约。

## CORS 联调复核（2026-11-27）

- 根因：5000 端口当时仍由旧 Flask 进程持有，该进程仅允许 5173；新代码的 5174 白名单并未由正在服务浏览器请求的进程加载。
- 已在 `create_app()` 中集中解析 `CORS_ORIGINS`，支持逗号分隔值、空格、引号和尾部斜杠；CORS 初始化在 Flask app factory 配置完成之后，并覆盖 `/api/*`（包含全部 `/api/v1/` 路由）。
- 重新启动实际监听 5000 的 Flask，显式传入 5173/5174 的 localhost 与 127.0.0.1 origins。
- 实际 HTTP OPTIONS 和 GET 验证 search、quote、history：均 HTTP 200，响应 `Access-Control-Allow-Origin: http://127.0.0.1:5174`。
- Chrome Headless 打开 5174 后检查：六个预设项、默认 SZ399001 报价、图表和八项指标均显示；三个核心请求与六个预设 quote 请求均 HTTP 200；Console error 和未处理异常均为 0。
- 后端测试：`python -m pytest -q` → 19 passed；前端 `npm run build` → 通过。
