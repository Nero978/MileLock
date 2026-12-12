# MileLock 发布与部署

`main` 上的 Backend、Frontend 和 Contracts CI 全部通过后，Release Drafter 为该提交生成或更新 GitHub Release 草稿。首版使用 `v0.1.0`，后续用 PR 标签计算版本。 `breaking` 升主版本，`enhancement` 升次版本，`bug`、`documentation` 和未分类变更默认升补丁版本。

- **手动发布**。在 GitHub Releases 打开草稿并发布为最新稳定版。发布事件启动 `Deploy release`。
- **自动发布**。给本次要发版的 PR 加 `release:publish`，再合并到 `main`。CI 全绿后工作流发布 Release，并显式触发 `Deploy release`。如果更新的提交已先到达 `main`，旧 CI 结果会跳过，这时可以发布最新草稿。
- **重新部署**。在 Actions 中重新运行失败的任务，或者在 `Deploy release` 选 `Run workflow` 并填当前最新稳定版的 tag。这会重新部署同一个 tag，不产生新 Release。

这是课程演示环境，部署只接受最新稳定版。工作流核对 tag 对应的提交属于 `main`，并且该提交的三项 CI 均已通过。它先构建前端，再在 Ethereum Sepolia 部署并检查四个合约，之后按同一个 SHA 部署 Render 和 Cloudflare Workers。

## 平台配置

1. **Render**。将 GitHub 私有仓库连接到 Render，通过 [render.yaml](../render.yaml) 创建 Blueprint，或用相同配置创建 Python Web Service。确认已关闭 Auto-Deploy。记下服务 ID（`srv-...`）和 HTTPS 根地址。在 GitHub Actions 集中配置 MySQL 参数。每次发布，工作流在触发指定 commit 的 Render 部署前逐项更新 MySQL 和钱包登录所需的环境变量，保留服务上的其他配置。需允许 `RENDER_API_KEY` 写入环境变量并触发部署。已有服务须应用新版启动命令和健康检查路径。Render 免费实例在启动命令中先执行 `alembic upgrade head` 再启动 API。迁移失败时服务不会就绪，CD 不会继续部署 Cloudflare。
2. **Cloudflare**。开通账户的 `workers.dev` 子域，建立可编辑 Workers 的 API Token。Wrangler 通过 [frontend/wrangler.jsonc](../frontend/wrangler.jsonc) 配置名为 `milelock` 的 Worker。默认公开 URL 为 `https://milelock.<账户子域>.workers.dev`。如果使用已绑定的自定义域，填该域名。由 GitHub Actions 部署，Cloudflare 侧无需另外开启基于 Git 的自动部署。
3. **GitHub**。在仓库的 Settings → Secrets and variables → Actions 保存以下内容。仓库级变量和 Secrets 即可使用，也可以集中配置在 `demo` environment。

| 类型 | 名称 | 值 |
| --- | --- | --- |
| Secret | `CLOUDFLARE_API_TOKEN` | 可编辑目标账户 Workers 的 Cloudflare API Token |
| Secret | `RENDER_API_KEY` | 能更新目标服务环境变量并触发部署的 Render API Key |
| Secret | `MYSQL_HOST` | Render 可连接的 MySQL 主机名或 IP |
| Secret | `MYSQL_PORT` | MySQL 端口，可省略，默认为 `3306` |
| Secret | `MYSQL_DATABASE` | 已创建的 MySQL 数据库名 |
| Secret | `MYSQL_USER` | MySQL 用户名，该账户需能运行迁移 |
| Secret | `MYSQL_PASSWORD` | 演示环境的 MySQL 密码 |
| Secret | `RESEND_API_KEY` | Resend 发信密钥，仅同步到 Render 后端 |
| Variable | `RESEND_FROM_EMAIL` | 已验证域名下的发件人，例如 `MileLock <noreply@example.com>` |
| Secret | `AUTH_JWT_SECRET` | JWT 签名密钥，可通过 `openssl rand -hex 32` 生成 |
| Secret | `SEPOLIA_RPC_URL` | 以太坊 Sepolia 的 RPC URL，链 ID 必须为 `11155111` |
| Secret | `SEPOLIA_DEPLOYER_PRIVATE_KEY` | 独立的测试网部署账户私钥，使用 `0x` 前缀，并给账户充值 Sepolia ETH 以支付部署 gas |
| Variable | `CLOUDFLARE_ACCOUNT_ID` | Cloudflare Account ID |
| Variable | `RENDER_SERVICE_ID` | Render 的 `srv-...` 服务 ID |
| Variable | `RENDER_API_ORIGIN` | Render 服务的 HTTPS 根地址，如 `https://milelock-api.onrender.com` |
| Variable | `MILELOCK_WEB_URL` | Cloudflare Worker 的公开 HTTPS 根地址，同时作为 Render 的 `AUTH_ORIGIN` |

在 GitHub 的 `demo` 环境中同时配置上述两项 Resend 设置。只配置一项会中止部署，两项均缺失时跳过同步并保留 Render 现有值。未配置发信服务时，邮箱验证码接口返回 503，其他功能可用。删除 GitHub 配置不会删除 Render 上已有的密钥。

工作流将 `AUTH_JWT_SECRET` 同步到 Render。旧版 Cookie 会话需要重新用钱包签名登录。GitHub 变量和 Secrets 的改动会在下一次运行发布工作流时同步。要对现有的最新稳定版应用配置，可以在 **Deploy release** 选择 **Run workflow** 并填写该 tag。本地环境继续读取 `backend/.env`。

Release Drafter 使用 GitHub 自动提供的 `GITHUB_TOKEN`。无需另外设置 PAT。自动发布的 Release 会显式调用 `workflow_dispatch`，因为内置 token 发布的 Release 不会自动触发另一个 `release` 工作流。

## Sepolia 合约与 MetaMask

Release 会通过 Foundry 将四个合约部署到 Sepolia，并在同一笔交易里完成两项合约绑定。部署脚本随后重新读取链上代码和绑定关系。只有校验通过后才继续发布网站。相同的合约构建会得到相同的一组合约地址，重跑或只改前后端时会复用现有合约和状态。

部署账户只用来发部署交易。组员在自己的 MetaMask 启用测试网络，选择 Ethereum Sepolia，准备 Sepolia ETH，然后在 MileLock 首页或项目工作台连接钱包，签名登录。首页会显示项目登记、托管、变更单和争议裁决的合约地址，也可以直接打开 Sepolia 区块浏览器。地址清单可从网站的 `/deployment.json` 或对应 GitHub Actions 运行的产物下载。

要演示业务交易，可在 Remix 用与该发布相同的 `MileLock.sol` 编译 ABI，再连接 Sepolia MetaMask，将首页上的已有地址通过 **Add Contract** 加载到 Remix。从 [README 的演示步骤](../README.md#在-remix-走一遍)执行创建项目、托管、验收、放款或分账。服务方与仲裁员也使用各自的 Sepolia 钱包。日常业务交易可直接在网站的 Projects 工作台完成，Remix 也可用于核对已有合约。

## PR 验证

任何 PR 都跑三项 CI。Backend 会连到临时 MySQL 8.4，升级到 Alembic head，验证迁移与模型一致，再测试签名登录、拒绝重复 nonce 和退出。Frontend 还会运行 Worker 测试和 Wrangler dry run，验证静态文件、转发和打包。Contracts 在本机 Anvil 部署并重跑同一合约版本，验证只广播一笔部署交易且合约地址保持一致。PR 本身不会发布 Release、向 Sepolia 广播或部署到云端。


## 数据库版本

组员需要准备现成的 MySQL 数据库和有 DDL 权限的数据库用户。开发时更新 SQLAlchemy 表定义后，在 `backend/` 运行 `uv run alembic revision --autogenerate -m "describe change"`，审查生成的迁移，再执行 `uv run alembic upgrade head` 和 `uv run alembic check`。提交迁移文件和对应模型变更。发布环境由 Render 启动命令自动升级。

## JWT 会话

签名成功时按钱包地址注册或查找用户。Access Token 最长有效 10 分钟，Refresh Token 从登录起有效 7 天。刷新会轮换 Refresh Token，临近第 7 天时，Access Token 的有效期也以该会话结束时间为上限。前端通过 Axios 请求 API，使用 `localStorage` 保存两枚 Token。普通鉴权只验 Access Token，首次恢复页面时才查询用户资料。退出会撤销 MySQL 会话并阻止刷新，已签发的 Access Token 到期后失效。旧版 Access Token 可以通过现有 Refresh Token 换成新版。
