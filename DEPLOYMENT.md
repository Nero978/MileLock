# MileLock 发布与部署

`main` 上的 Backend、Frontend 和 Contracts CI 全部通过后，Release Drafter 为该提交生成或更新 GitHub Release 草稿。首版使用 `v0.1.0`，后续用 PR 标签计算版本。 `breaking` 升主版本，`enhancement` 升次版本，`bug`、`documentation` 和未分类变更默认升补丁版本。

- **手动发布**。在 GitHub Releases 打开草稿并发布为最新稳定版。发布事件启动 `Deploy release`。
- **自动发布**。给本次要发版的 PR 加 `release:publish`，再合并到 `main`。CI 全绿后工作流发布 Release，并显式触发 `Deploy release`。如果更新的提交已先到达 `main`，旧 CI 结果会跳过，这时可以发布最新草稿。
- **重新部署**。在 Actions 中重新运行失败的任务，或者在 `Deploy release` 选 `Run workflow` 并填当前最新稳定版的 tag。这会重新部署同一个 tag，不产生新 Release。

部署只接受最新稳定版。它会核对 tag 对应的提交属于 `main`，并且该提交的三项 CI 均已通过。工作流先构建前端产物，再指定同一个 SHA 部署 Render。Render 报告目标提交已上线且健康检查通过后，才部署 Cloudflare Worker。最后检查 `/status` 的 SPA 回退、`/api/health` 的代理返回值和 Worker 返回的发布 SHA。

## 平台配置

1. **Render**。将 GitHub 私有仓库连接到 Render，通过 [render.yaml](render.yaml) 创建 Blueprint，或用相同配置创建 Python Web Service。确认已关闭 Auto-Deploy。记下服务 ID（`srv-...`）和 HTTPS 根地址。数据库启用后，将 `MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_DATABASE`、`MYSQL_USER`、`MYSQL_PASSWORD` 配置在 Render 服务中。现有健康检查只验证 API，对外发布数据库功能时也要验证 `/api/ready`。
2. **Cloudflare**。开通账户的 `workers.dev` 子域，建立可编辑 Workers 的 API Token。Wrangler 通过 [frontend/wrangler.jsonc](frontend/wrangler.jsonc) 配置名为 `milelock` 的 Worker。默认公开 URL 为 `https://milelock.<账户子域>.workers.dev`。如果使用已绑定的自定义域，填该域名。由 GitHub Actions 部署，Cloudflare 侧无需另外开启基于 Git 的自动部署。
3. **GitHub**。在仓库的 Settings → Secrets and variables → Actions 保存以下内容。仓库级变量和 Secrets 即可使用，也可以集中配置在 `production` environment。

| 类型 | 名称 | 值 |
| --- | --- | --- |
| Secret | `CLOUDFLARE_API_TOKEN` | 可编辑目标账户 Workers 的 Cloudflare API Token |
| Secret | `RENDER_API_KEY` | 能部署目标服务的 Render API Key |
| Variable | `CLOUDFLARE_ACCOUNT_ID` | Cloudflare Account ID |
| Variable | `RENDER_SERVICE_ID` | Render 的 `srv-...` 服务 ID |
| Variable | `RENDER_API_ORIGIN` | Render 服务的 HTTPS 根地址，如 `https://milelock-api.onrender.com` |
| Variable | `MILELOCK_WEB_URL` | Cloudflare Worker 的公开 HTTPS 根地址 |

Release Drafter 使用 GitHub 自动提供的 `GITHUB_TOKEN`。无需另外设置 PAT。自动发布的 Release 会显式调用 `workflow_dispatch`，因为内置 token 发布的 Release 不会自动触发另一个 `release` 工作流。

## 手动部署 Solidity 合约

合约变更时，在发版前用 [README 的 Remix 部署流程](README.md#用-remix-部署)将四个合约部署到测试网并完成绑定。把对应源码提交、链 ID、合约地址、交易哈希和 ABI 记录在随版本提交的部署记录中。前后端改动无需重复部署合约。部署账户和签名仍在 MetaMask，GitHub Actions 不保存钱包私钥，也不发送链上交易。

## PR 验证

任何 PR 都跑原来的三项 CI。Frontend 还会运行 Worker 测试和 Wrangler dry run，仅验证静态文件、转发逻辑和打包。PR 本身不会创建 Release 或部署到云端。
