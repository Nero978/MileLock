# MileLock

[English](README.md) · **简体中文**

*Milestone Escrow with Change Orders and Dispute Resolution*

MileLock 是面向小企业和自由职业者的里程碑付款托管课程项目。客户按里程碑预存款项，验收后放款。双方可以通过变更单调整工作范围、金额或截止日期。发生争议时，由项目开始时双方选定的仲裁员裁决款项分配。

产品范围见 [项目摘要](docs/PROJECT.md)。

| 目录 | 内容 |
| --- | --- |
| `backend/` | Python 3.12、uv、FastAPI、SQLAlchemy、Alembic 和 Ruff |
| `frontend/` | Vue 3 SPA、Vue Router、Vite、TDesign Vue Next、ESLint 和 Prettier |
| `contracts/` | 可在 Remix 上传部署的四个 Solidity 合约，以及 Foundry 流程测试 |

## 本地开发

在两个终端分别运行。前端需要 Node.js 22.13 以上的 22.x，或 Node.js 24 及以上。

### 后端

```bash
cd backend
uv sync --locked
cp .env.example .env # 填写 MySQL 参数与 AUTH_JWT_SECRET 后继续
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

后端模块职责与目录说明见 [backend/README.md](backend/README.md)。

打开 [FastAPI 文档](http://127.0.0.1:8000/docs)。`GET /api/health` 检查 API，`GET /api/ready` 在配置 MySQL 时检查数据库连接。API 和 Alembic 都从 `backend/.env` 读取配置。数据库和用户由组员自行创建。默认本地前端为 `http://localhost:5173`，若使用其他端口或域名，请同步修改 `AUTH_ORIGIN`。

### 前端

```bash
cd frontend
npm ci
npm run dev
```

## 代码检查

```bash
(cd backend && uv run ruff check . && uv run ruff format --check .)
(cd frontend && npm test && npm run lint && npm run format:check && npm run build)
(cd contracts && forge test)
```

格式化命令为 `uv run ruff format .`（后端）和 `npm run format`（前端）。Foundry 只用于本地测试，Remix 部署只需一个 Solidity 文件。

## 发版与部署

使用 [发布与部署说明](docs/DEPLOYMENT.md) 配置 GitHub Actions、Sepolia、Cloudflare Workers 和 Render。Remix 也可连接 MetaMask 与已部署的 Sepolia 合约交互。
