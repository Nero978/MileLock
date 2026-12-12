# MileLock

*Milestone Escrow with Change Orders and Dispute Resolution*

MileLock 是面向小企业和自由职业者的里程碑付款托管课程项目。产品范围见 [项目摘要](docs/PROJECT.md)。

| 目录 | 内容 |
| --- | --- |
| `backend/` | Python 3.12、uv、FastAPI、SQLAlchemy、Alembic 和 Ruff |
| `frontend/` | Vue 3 SPA、Vue Router、Vite、TDesign Vue Next、ESLint 和 Prettier |
| `contracts/` | 可在 Remix 上传部署的四个 Solidity 合约，以及 Foundry 流程测试 |

## 本地开发

在两个终端分别运行。前端需要 Node.js 22.13 以上的 22.x，或 Node.js 24 及以上。

**后端**

```bash
cd backend
uv sync --locked
cp .env.example .env # 填写你自己的 MySQL 参数后继续
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

打开 [FastAPI 文档](http://127.0.0.1:8000/docs)。`GET /api/health` 检查 API，`GET /api/ready` 在配置 MySQL 时检查数据库连接。API 和 Alembic 都从 `backend/.env` 读取配置。数据库和用户由组员自行创建。默认本地前端为 `http://localhost:5173`，若使用其他端口或域名，请同步修改 `AUTH_ORIGIN`。

**前端**

```bash
cd frontend
npm ci
npm run dev
```

打开 [MileLock](http://localhost:5173)。首页可以连接 MetaMask，System status 页面通过 Vite 的代理访问 FastAPI。发布前端构建时，托管端需要让 Vue 路由回退到 `index.html`，并把 `/api` 转发给 FastAPI。

## 代码检查

```bash
(cd backend && uv run ruff check . && uv run ruff format --check .)
(cd frontend && npm run lint && npm run format:check && npm run build)
(cd contracts && forge test)
```

格式化命令为 `uv run ruff format .`（后端）和 `npm run format`（前端）。Foundry 只用于本地测试，Remix 部署只需一个 Solidity 文件。

## 用 Remix 部署

1. 打开 [Remix](https://app.remix.live)，上传 [contracts/src/MileLock.sol](contracts/src/MileLock.sol)。选 Solidity **0.8.28**、EVM **Cancun**，开启优化并设为 **200 runs**，然后编译。
2. 在 Deploy & Run 选择 Remix VM，可用下面的步骤本地部署。使用已发布的 Sepolia 合约时，连接 MetaMask 的 Sepolia 网络，在 Deploy & Run 通过 Add Contract 加载首页的四个地址，然后直接走业务演示。
3. 部署 `ProjectRegistry`，再以 Registry 地址为参数部署 `MilestoneEscrow`。
4. 以 Escrow 地址为参数，分别部署 `ChangeOrderManager` 和 `DisputeResolution`。
5. 用部署账户调用 Registry 的 `setChangeOrders(managerAddress)` 和 Escrow 的 `setDisputeResolution(resolutionAddress)`。这两次绑定各只能设置一次。

### 在 Remix 走一遍

1. 用客户账户在 Registry 调用 `createProject(freelancer, arbitrator)`，再调用 `addMilestone(projectId, amount, dueAt, scopeHash)`。金额传 wei，截止日传未来的 Unix 秒数，摘要传非零 `bytes32`。首个项目和里程碑 ID 均为 1。
2. 切换到服务方账户，调用 `acceptProject(projectId, expectedMilestones)`。切回客户，设置 Remix 的 `Value` 为里程碑金额，调用 Escrow 的 `fund(milestoneId, 1)`。
3. 服务方用 `submit(milestoneId, 1, deliveryHash)` 提交交付。客户用 `approve(milestoneId, deliveryHash)` 验收，服务方用 `withdraw()` 提取已结算款项。调用非 payable 方法前将 Remix 的 `Value` 重设为 0。
4. 在另一个里程碑可演示变更单或争议。变更单在首次提交交付前提出，提议方自动同意，另一方调用 `setApproval(proposalId, true)`，客户用 `applyChange(proposalId)` 激活。已托管时随交易补足差额。服务方提交交付时传入更新后的版本号。
5. 交付后，客户或服务方可调用 `openDispute(milestoneId, evidenceHash)`。仲裁员调用 `rule(milestoneId, freelancerShare)`，客户和服务方分别提取自己的份额。

当前版本面向本地链和测试网。浏览器界面已支持钱包签名登录和项目工作台。连接 Sepolia 后可以创建项目、管理里程碑、处理变更单与争议。页面读取已发布的 `/deployment.json`。如在本机演示，可将有效的地址清单放在 `frontend/public/deployment.json`，或在同一个公开演示入口访问。合约中的截止日是可查询的条款，超时后没有自动结算。

## 发版与部署

使用 [发布与部署说明](docs/DEPLOYMENT.md) 配置 GitHub Actions、Sepolia、Cloudflare Workers 和 Render。Remix 也可连接 MetaMask 与已部署的 Sepolia 合约交互。
