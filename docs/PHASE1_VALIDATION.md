# Phase 0 / Phase 1 实际验证记录

验证日期：2026-11-27（Asia/Shanghai）。数据日期固定为 Mock 锚点 2025-01-02，不代表本次验证日期的真实行情。

## Phase 0

- 单仓库目录已创建；前端、后端和 `docs/` 分层。
- Flask 与 Vue/Vite/TypeScript 分别独立启动。
- Python 依赖通过 `backend/requirements.txt` 锁定；npm 依赖由 `frontend/package-lock.json` 锁定。
- 健康接口返回 HTTP 200；README 提供本地启动步骤与环境变量。
- `npm audit --audit-level=moderate`：0 vulnerabilities。

## Phase 1

- `python -m pytest -q`：14 passed。
- `npm run build`：TypeScript 检查及 Vite production build 通过。
- 浏览器实测：Chrome Headless 打开 `http://127.0.0.1:5173/`，首次自动展示 `SZ399001 / 深证成指`；搜索 `AAPL`、`NVDA`、`00700.HK` 后分别展示苹果公司、英伟达、腾讯控股。
- Chrome DevTools Network 实测，上述三次查询分别请求 `http://127.0.0.1:5000/api/v1/stocks/{symbol}/quote`，均返回 HTTP 200；浏览器 Console error 为空。
- CORS preflight 响应包含 `Access-Control-Allow-Origin: http://127.0.0.1:5173`。
- REST 检查：`NVDA` 的 1Y 历史返回 252 点；`SZ399001` 报价与历史末收盘一致；合法未知代码返回明确的 `模拟标的` 元数据。

## 尚未执行

Phase 2 的完整行情工作台、Lightweight Charts 图表交互与响应式验收尚未开始；云端部署及课程报告属于后续 Phase 4/5。
