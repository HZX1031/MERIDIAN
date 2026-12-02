# Phase 4 本地部署适配验证

日期：2026-12-02（Asia/Shanghai）。本文件记录本机代码/构建验证；没有连接教师服务器、上传文件、启动 TCP 服务或验证公网访问。

## 改造内容

- `frontend/src/api.ts`：开发模式沿用 `VITE_API_BASE_URL`（默认 `http://127.0.0.1:5000`）；Vite production bundle 固定使用同源 `/api/v1`。
- `backend/app.py`：Flask app factory 改为 API-only，不自行猜测或托管静态目录；现有 API/CORS 契约保留。
- `backend/wsgi.py`：新增生产部署入口 `wsgi:app`。从项目根的 `frontend/dist` 提供 `/`、静态资源和无扩展名 Vue 路由；API 未命中返回 JSON 404，静态文件缺失返回 JSON 404，dist 缺失返回明确 JSON 503。
- `backend/gunicorn.conf.py`：从 `PORT` 读取内部监听端口，校验范围后绑定 `0.0.0.0:<PORT>`；worker 数可用 `WEB_CONCURRENCY` 配置。
- `gunicorn==23.0.0` 已存在于依赖锁定文件，无重复添加。
- `backend/tests/test_wsgi.py`：覆盖生产入口首页、构建资源、SPA 路由、health/search/quote/history、API 错误、缺失静态资源和 dist 缺失。
- `docs/DEPLOYMENT.md`：WinSCP 上传目录、SSH 首次运行、日志、nohup、可选 systemd、端口映射、故障排查。

## 本地测试结果

- `cd backend; python -m pytest -q` → **31 passed**。
- `cd frontend; npm run build` → TypeScript 检查及 Vite production build **通过**。
- 对真实构建目录 `frontend/dist` 使用 Flask test client（没有启动服务）：`/`、`/api/v1/health`、search、SZ399001 quote、history 均为 200；实际 CSS asset 为 200；缺失 asset 为 JSON 404；报价价格与历史末收盘一致。`WSGI_DIST_INTEGRATION=PASS`。
- 检查 production JS bundle：包含 `/api/v1`，不包含 `http://127.0.0.1:5000`。
- 本轮未连接服务器；IP、SSH/外部/内部端口、映射、权限均未提供；**公网可访问和 SSH 退出后持续运行尚未验收**。
