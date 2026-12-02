# MERIDIAN Phase 4 · 教师 Linux 服务器部署手册

本文描述**本地生产部署适配**和供用户在教师提供的 Linux 服务器上执行的操作。编写时未连接服务器、未上传文件、未修改服务器防火墙或系统服务。外网可访问、SSH 断线后持续运行等公网验收必须在用户完成实际部署后重新验证。

## 1. 架构与参数

浏览器只访问一个教师提供的公网入口；Flask/Gunicorn 同时提供 Vue 构建文件和 `/api/v1/*` API，因此生产前端使用同源相对路径，不需要 CORS，也不访问 localhost。

```text
浏览器 → http://<SERVER_IP>:<EXTERNAL_PORT>/
                       │ 教师提供的端口转发 / 映射
                       ▼
               0.0.0.0:<INTERNAL_PORT>
                 Gunicorn → wsgi:app
                 ├── Vue 静态文件：frontend/dist/
                 └── Flask API：/api/v1/*
```

部署前从教师/服务器管理员取得并填写以下值；不能从本地代码推断：

| 占位符 | 含义 | 填写位置 |
| --- | --- | --- |
| `<SERVER_IP>` | 服务器 IP 或教师给的主机名 | WinSCP Host name、SSH 命令、验收 URL |
| `<SSH_PORT>` | SSH 服务端口；不一定是 22 | WinSCP Port number、`ssh -p` |
| `<SSH_USER>` | 登录用户名 | WinSCP User name、SSH 命令 |
| `<REMOTE_ROOT>` | 该用户可写的项目绝对路径，如其 home 下的目录 | SSH 的 `cd` 命令；不要猜系统目录或写入其他用户目录 |
| `<EXTERNAL_PORT>` | 浏览器实际访问的端口 | 最终 URL。可能与内部端口相同，也可能由校方映射 |
| `<INTERNAL_PORT>` | 服务器上 Gunicorn 绑定的 TCP 端口 | SSH 的 `PORT` 环境变量 |
| `<WEB_CONCURRENCY>` | Gunicorn worker 数；低内存课程服务器可先设 `1` | 当前用户的 shell 环境变量 |

**端口映射约束：** `--bind 0.0.0.0:<INTERNAL_PORT>` 只让进程监听服务器网卡。它不会自动创建 `<EXTERNAL_PORT> → <INTERNAL_PORT>` 映射，也不会打开防火墙。如果管理员提供的外部端口映射到另一个内部端口，Gunicorn 必须绑定指定内部端口；只有确认无需映射且该端口获准监听时，两者才填同一个值。未经授权不要修改防火墙或系统网络规则。

## 2. 本地生产构建

在 `D:\zuoye\frontend` 执行：

```powershell
npm ci
npm run build
```

这会生成 `frontend/dist/index.html` 和 `frontend/dist/assets/*`。Vite 的 production 替换规则会让 `frontend/src/api.ts` 在生产包中使用 `/api/v1`；开发服务器仍默认请求 `http://127.0.0.1:5000/api/v1`，也可用 `VITE_API_BASE_URL` 改写开发 API 根地址。不要给生产构建设置指向 localhost 的 `VITE_API_BASE_URL`。

本地验证目录结构（无需启动服务）：

```text
D:\zuoye\
├── backend\wsgi.py
├── backend\app.py
├── backend\api\
├── backend\services\
├── backend\requirements.txt
├── backend\gunicorn.conf.py
└── frontend\dist\
    ├── index.html
    └── assets\...
```

## 3. WinSCP 上传范围

**推荐：先在本机构建，再上传完整的 `backend/` 和 `frontend/` 文件夹。** 由于部署入口默认从项目根目录下 `frontend/dist/` 读取文件，远端必须保持如下相邻目录结构；不要把 `dist` 单独传到 `backend` 里，也不要把 `backend` 内文件展平到项目根目录。

```text
<REMOTE_ROOT>/meridian/
├── backend/
│   ├── app.py
│   ├── wsgi.py
│   ├── gunicorn.conf.py
│   ├── requirements.txt
│   ├── api/
│   └── services/
└── frontend/
    └── dist/
        ├── index.html
        └── assets/
```

如果要在服务器构建前端，也需要上传 `frontend/src/`、`package.json`、`package-lock.json` 和 Vite/TypeScript/Tailwind/PostCSS 配置，并在服务器安装 Node/npm 后运行 `npm ci && npm run build`。课程服务器未必提供 Node，因此更简单的方案是本地构建，只上传生成的 `frontend/dist/` 与 Flask 源码。

请不要上传或放入仓库：`node_modules/`、`.venv/`、`__pycache__/`、`.pytest_cache/`、本地 `.env.local`、SSH 私钥/密码、任何真实密钥、`.chrome-cdp/` 缓存。`docs/`、`README.md`、`skills-lock.json`、`.agents/` 对服务运行不是必需；课程归档可另行保留在 GitHub/本地项目中，不必传到服务器运行目录。

WinSCP 操作：选择 **SFTP**；Host name 填 `<SERVER_IP>`、Port number 填 `<SSH_PORT>`、User name 填 `<SSH_USER>`，按学校实际认证方式登录。左侧打开本地 `D:\zuoye`，右侧进入用户有权写入的 `<REMOTE_ROOT>`，上传 `backend/` 和带已构建 `dist/` 的 `frontend/`。不要覆盖不属于自己的文件夹。

## 4. SSH 首次安装和前台冒烟检查

从 PowerShell 登录：

```powershell
ssh -p <SSH_PORT> <SSH_USER>@<SERVER_IP>
```

在 Linux shell 中确认目录、Python 和用户可写权限：

```sh
cd <REMOTE_ROOT>/meridian
python3 --version
test -f backend/wsgi.py && test -f frontend/dist/index.html
```

若服务器 Python 缺少 `venv` 支持，先查看教师/管理员提供的安装方式；无需管理员权限时不要执行 `sudo apt install` 等系统修改命令。建立用户目录内的虚拟环境并安装项目依赖：

```sh
cd <REMOTE_ROOT>/meridian/backend
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

配置当前用户 shell 环境变量。将占位符替换为教师分配值；生产前端与 Flask 同源，所以 `CORS_ORIGINS` 留空即可。`DATA_SOURCE` 固定为 mock，不需要密钥：

```sh
export DATA_SOURCE=mock
export CORS_ORIGINS=
export PORT=<INTERNAL_PORT>
export WEB_CONCURRENCY=<WEB_CONCURRENCY>
```

先以前台方式运行，观察启动和日志（此时断开 SSH 会停止进程，只用于冒烟检查）：

```sh
cd <REMOTE_ROOT>/meridian/backend
. .venv/bin/activate
gunicorn --config gunicorn.conf.py wsgi:app
```

另开 SSH 会话测试本机内部端口：

```sh
curl -i http://127.0.0.1:<INTERNAL_PORT>/
curl -i http://127.0.0.1:<INTERNAL_PORT>/api/v1/health
curl -i http://127.0.0.1:<INTERNAL_PORT>/api/v1/stocks/search
curl -i http://127.0.0.1:<INTERNAL_PORT>/api/v1/stocks/SZ399001/quote
curl -i 'http://127.0.0.1:<INTERNAL_PORT>/api/v1/stocks/SZ399001/history?range=1M'
```

检查首页 HTML 引用的 `/assets/...` 文件也能返回 200，再用浏览器从**外部入口**验收 `http://<SERVER_IP>:<EXTERNAL_PORT>/`。本机 curl 成功不等于公网映射成功。若公网失败但本机成功，联系教师/管理员核实 `<EXTERNAL_PORT>`、端口映射和访问策略；不要自行改防火墙。

## 5. 无管理员权限后台持续运行（nohup）

确认前台冒烟测试通过后，退出前台进程（`Ctrl+C`），然后从**同一用户账号**启动后台进程：

```sh
cd <REMOTE_ROOT>/meridian/backend
. .venv/bin/activate
export DATA_SOURCE=mock
export CORS_ORIGINS=
export PORT=<INTERNAL_PORT>
export WEB_CONCURRENCY=<WEB_CONCURRENCY>
mkdir -p <REMOTE_ROOT>/meridian/backend/logs <REMOTE_ROOT>/meridian/backend/run
nohup ./.venv/bin/gunicorn --config gunicorn.conf.py wsgi:app \
  > <REMOTE_ROOT>/meridian/backend/logs/gunicorn.log 2>&1 < /dev/null &
echo $! > <REMOTE_ROOT>/meridian/backend/run/gunicorn.pid
```

确认进程与 HTTP：

```sh
cat <REMOTE_ROOT>/meridian/backend/run/gunicorn.pid
ps -p "$(cat <REMOTE_ROOT>/meridian/backend/run/gunicorn.pid)" -o pid=,args=
curl -fsS http://127.0.0.1:<INTERNAL_PORT>/api/v1/health
```

`nohup` 将进程与 SSH 终端输入/挂断信号隔离，正常情况下退出 WinSCP、SSH 或本地电脑后进程仍继续运行；但它**不提供开机自启、进程崩溃自动拉起或服务器重启后恢复**。部分学校服务器策略会在 SSH 会话结束后清理用户进程；若遇到这种策略，只能询问管理员是否提供用户级服务管理方式，不能声称 nohup 保证永久运行。

### 日志、停止与重启

```sh
# 实时查看日志
tail -f <REMOTE_ROOT>/meridian/backend/logs/gunicorn.log

# 正常停止当前用户启动的 master 进程
kill -TERM "$(cat <REMOTE_ROOT>/meridian/backend/run/gunicorn.pid)"

# 重新启动：重新执行本节的 export 和 nohup 命令
```

确认 pid 文件指向自己的 MERIDIAN Gunicorn 后再停止；不要按端口盲杀其他用户进程。重新上传文件后先停止旧进程，完成文件替换和新构建后再启动。注意 `nohup` 环境变量不会自动跨 shell 保存，每次启动前都要重新 export。

## 6. 可选 systemd（仅管理员明确授权时）

system-wide `/etc/systemd/system` 一般需要管理员权限。本任务没有授权修改系统服务。若服务器管理员允许**用户级 systemd** 且 `systemctl --user` 可用，可让管理员或用户在自己的配置目录创建 `~/.config/systemd/user/meridian.service`，内容中的用户名和路径均须替换：

```ini
[Unit]
Description=MERIDIAN Flask + Vue service
After=network.target

[Service]
Type=simple
WorkingDirectory=<REMOTE_ROOT>/meridian/backend
Environment=DATA_SOURCE=mock
Environment=CORS_ORIGINS=
Environment=PORT=<INTERNAL_PORT>
Environment=WEB_CONCURRENCY=<WEB_CONCURRENCY>
ExecStart=<REMOTE_ROOT>/meridian/backend/.venv/bin/gunicorn --config gunicorn.conf.py wsgi:app
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
```

启动和查看（用户级 manager 已由服务器提供时）：

```sh
systemctl --user daemon-reload
systemctl --user enable --now meridian.service
systemctl --user status meridian.service
journalctl --user -u meridian.service -f
systemctl --user restart meridian.service
systemctl --user stop meridian.service
```

用户级 systemd 需要主机支持用户 manager；退出登录后继续运行还可能需要管理员为该账号启用 linger。没有权限/服务不可用时，不要修改 `/etc` 或尝试绕过策略，使用 nohup 并接受其局限，或请求管理员支持。

若获准使用用户级 unit，可先在 SSH 里运行 `mkdir -p ~/.config/systemd/user`，再用 `nano ~/.config/systemd/user/meridian.service` 写入上面的 unit 内容；保存后执行上述 `systemctl --user` 命令。请先把 `<REMOTE_ROOT>`、`<INTERNAL_PORT>`、`<WEB_CONCURRENCY>` 替换成真实值，不能把尖括号占位符原样留在 unit 中。

## 7. 常见问题排查

| 现象 | 检查 |
| --- | --- |
| Gunicorn 报 `PORT` 未设置/非法 | 确认 `export PORT=<INTERNAL_PORT>` 已在当前 shell 执行，端口是十进制 1–65535。 |
| 首页返回 `FRONTEND_NOT_BUILT` 503 | 确认远端结构为 `meridian/frontend/dist/index.html`，且不是只上传了 backend。 |
| 首页 200 但 JS/CSS 404 | 检查 `index.html` 引用的 `/assets/...` 文件是否都在 `frontend/dist/assets/`，重传完整 `dist/`。 |
| `/api/v1/*` 返回 Flask JSON 404 | 检查 Gunicorn 是否运行 `wsgi:app`，不要误启动仅供旧环境的 app 目标或指向错误目录。 |
| 浏览器请求 localhost/CORS 错误 | 说明部署时拿了开发构建或缓存页面。重新执行不含 localhost `VITE_API_BASE_URL` 的 `npm run build`，上传新 `dist` 并强制刷新。生产由同源 `/api/v1` 请求，不应依靠 CORS。 |
| 本机 curl 成功、公网打不开 | 检查教师给的外部/内部端口映射、IP/访问限制；联系管理员，不自行改防火墙。 |
| SSH 断开后服务停止 | 检查 `ps` 和日志；若主机清理用户后台进程，询问用户级 systemd/linger 或管理员托管方案。 |
| `Address already in use` | 检查自己用户的进程/端口授权；不要终止未知进程，向教师确认允许的内部端口。 |
| 服务启动后崩溃 | `tail -n 200 .../gunicorn.log`，检查 Python/依赖版本、目录权限、dist 路径和环境变量。 |

## 8. 本地部署适配验收边界

本地可验证：生产前端使用 `/api/v1`、Vue `dist` 能被 WSGI Flask 入口服务、现有 health/search/quote/history 契约保留、静态资源缺失与 API 404 返回 JSON 错误、Gunicorn 配置可按 `PORT` 绑定 `0.0.0.0`。

本地测试通过和本地构建通过仅说明部署适配代码工作，**不能证明教师服务器已上传成功、外部端口映射正确、SSH 退出后进程持续运行或公网可访问**。这些验收待用户按本手册实际部署后执行并记录。
