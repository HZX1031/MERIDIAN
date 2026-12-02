# MERIDIAN · 经纬

Vue 3 + Vite + TypeScript 前端与 Flask REST 后端组成的股票行情工作台。Phase 0–3 已完成，Phase 4 的本地部署适配已完成：通过真实 HTTP 请求 Flask 获取确定性 Mock 行情，提供六个预设标的、代码/中文名/拼音搜索、报价、Lightweight Charts 图表及八项盘口指标。所有行情均为模拟数据，非实时行情。教师服务器尚未实际部署。

## 项目结构

```text
backend/        Flask API、Mock 行情服务与 pytest 测试
frontend/       Vue 3 + Vite + TypeScript 查询界面
docs/           原始产品/设计/API/实施规范及接口说明
```

## 本地启动

需要 Python 3.10+、Node.js 20+ 和 npm。

### 后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DATA_SOURCE = "mock"
$env:CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"
flask --app app run --host 127.0.0.1 --port 5000
```

### 前端（另开终端）

```powershell
cd frontend
npm ci
npm run dev
```

打开 Vite 输出的本地地址。默认查询 `SZ399001`；也可输入 `AAPL`、`NVDA`、`00700.HK` 或格式合法的其他代码。请求直接发往 Flask 的 `http://127.0.0.1:5000/api/v1`。

## 验证

```powershell
cd backend
python -m pytest -q
```

```powershell
cd frontend
npm run build
```

健康检查：`GET http://127.0.0.1:5000/api/v1/health`。接口、字段、数据口径及确定性规则见 [API 契约](docs/API.md)。Phase 4 本地适配和 WinSCP/SSH 手册见 [DEPLOYMENT.md](docs/DEPLOYMENT.md)，其本地验证结果见 [PHASE4_LOCAL_VALIDATION.md](docs/PHASE4_LOCAL_VALIDATION.md)。完整项目状态、课程要求对照、历史测试证据及一页报告写作指南见 [项目交接说明](docs/PROJECT_HANDOFF.md)。阶段验证记录见 `docs/PHASE1_VALIDATION.md`、`docs/PHASE2_VALIDATION.md` 和 `docs/PHASE3_VALIDATION.md`。原始需求基准见 [MERIDIAN_dev_requirement.html](docs/MERIDIAN_dev_requirement.html)。

## 环境变量

后端：`DATA_SOURCE=mock`；`CORS_ORIGINS` 为逗号分隔的精确前端 origin。默认允许 localhost/127.0.0.1 的 Vite 5173、5174 地址（5173 被占用时 Vite 会自动尝试下一端口）。生产部署时仍只配置实际前端 origin。

前端：复制 `.env.example` 为 `.env.local` 并设置 `VITE_API_BASE_URL`。本地默认值为 `http://127.0.0.1:5000`，不可在此根地址重复添加 `/api/v1`。

## 数据说明

数据由后端基于 SHA-256 稳定种子生成，锚定在 2025-01-02，目的是可重复的课程演示，不表示真实证券、实际交易日历或实时行情。合法未知代码会显示“模拟标的”，不伪装成真实公司。Phase 4 当前仅完成本地部署适配和手册；GitHub 远程仓库、教师服务器部署/公网验证与正式课程报告尚未完成。
