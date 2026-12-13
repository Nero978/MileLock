# 后端目录

参考 [pixelbox-back](https://github.com/Nero978/pixelbox-back) 的模块组织方式，将 HTTP 路由、业务逻辑、配置、数据库和模型分开。

```text
app/
  main.py                 # 应用工厂和 ASGI 入口
  core/config.py          # 环境变量与配置校验
  db/
    base.py               # 共享 SQLAlchemy metadata
    session.py            # 数据库引擎
  models/
    user.py               # 用户表
    auth.py               # 钱包挑战与认证会话表
    project.py            # 项目资料与内容版本表
  schemas/
    user.py               # 用户资料模型
    auth.py               # 认证请求与响应模型
    project.py            # 项目资料请求与响应
    content.py            # 内容摘要与版本请求响应
  routes/
    router.py             # 汇总路由，统一 /api 前缀
    auth/
      router.py           # 参数、Origin 校验、响应和缓存头
      dependencies.py     # Origin 校验与 Bearer token 提取
      service.py          # 签名认证、用户注册、刷新及会话撤销
    projects/
      router.py           # 项目列表和资料读写
      service.py          # 链上列表筛选、角色校验与资料持久化
    content/
      router.py           # 内容摘要、草稿与确认
      service.py          # 版本化内容与交易核对
    system/
      router.py           # /health 和 /ready 路由
      service.py          # 健康状态与数据库就绪检查
  utils/jwt_session.py    # JWT 签发、解析和会话声明
  utils/content_hash.py   # 与前端一致的 ABI 内容摘要
  utils/chain.py          # Sepolia eth_call / receipt 辅助函数
alembic/                  # 已有迁移及 metadata 注册入口
tests/                    # API 回归测试（认证和健康检查）
```

新增业务时，在 `routes/<业务>/` 中分别编写 `router.py` 和 `service.py`，再由
`routes/router.py` 注册。路由负责 HTTP 输入和输出；业务函数不接收 FastAPI
`Request` 或 `Response`，通过显式参数处理业务及数据库事务。请求和响应结构放入
`schemas/`，表定义放入 `models/` 并在 `models/__init__.py` 注册，供 Alembic 发现。

继续从 `backend/` 启动 `uv run uvicorn app.main:app --reload`，配置仍读取 `.env`。
本次只整理代码，API 路径、JWT 行为、数据库表及已有迁移保持一致。

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python -m unittest discover -s tests
```

测试默认使用内存 SQLite；CI 设置 `MILELOCK_TEST_MYSQL=1` 时，认证和内容版本测试使用临时 MySQL。

## 数据库表

当前应用使用 `users`、`wallet_challenges`、`auth_sessions`、`project_profiles`、
`content_versions`、`email_verifications`、`term_bindings`、`activity_bindings` 八张表，另有 Alembic 管理的 `alembic_version`。

`0003_remove_wallet_sessions` 迁移删除旧版 Cookie 认证遗留的 `wallet_sessions`。
`0004_project_profiles` 保存链下项目名称、简介和需求；
`0005_content_versions` 保存条款/交付/变更/证据的草稿与已确认版本。
`0006_profile_email` 保存邮箱验证记录。
`0007_term_bindings` 把已确认原文关联到链上里程碑和变更提案。
通过 `uv run --locked alembic upgrade head` 应用。

## 项目列表

- `GET /api/projects/{chain_id}/{registry_address}` 返回链上项目及当前参与者可见的 MySQL 标题。支持 `title` 子串搜索、`role=all|client|freelancer|arbitrator|viewer`、`status=all|pending|in_progress|disputed|completed`，以及 `limit` 和 `before` 游标分页。`next` 可作为下一页的 `before`；角色和状态根据链上数据筛选，标题仅对项目参与方返回。项目状态在同一区块计算，未接受为待接受，已接受且存在争议为争议中，全部里程碑已结算为已完成，其余为进行中。旧版查询参数 `accepted` 仍匹配所有已接受项目。
- `POST /api/projects/{chain_id}/{registry_address}/profiles/batch` 接收 `{ "project_ids": [1, 2] }`，一次返回当前参与方有权查看的项目标题，供已有链上列表批量补充标题使用。
- 既有 `GET`/`PUT /api/projects/{chain_id}/{registry_address}/{project_id}` 用于单个项目资料读取和编辑；只有客户可编辑，项目参与方可读取标题、简介和需求。已登录用户也可读取链上公开的三方钱包地址及昵称，响应不包含电子邮件。

## 里程碑条款与变更

1. 使用 `POST /api/content/versions` 保存草稿。初始条款使用 `milestone_terms` 和 ProjectRegistry 地址，变更使用 `change_order` 和 ChangeOrderManager 地址。每个草稿使用独立的 subject key。
2. 钱包交易确认后，调用 `POST /api/content/versions/{id}/confirm`，在原有参数外传入 `terms` 对象，包含 `registry` 和 `project_id`。服务端从交易输入和事件读取金额、期限、摘要及业务 ID，校验发送者和链上角色。重复确认相同绑定不会新增版本。
3. 项目参与方可通过 `GET /api/content/terms` 查询原文，参数为 `chain_id`、`registry`、`project_id`、`milestone_id`。通用版本列表只返回当前作者的记录。ID、金额、时间戳和基础版本在绑定记录中均为十进制字符串。
4. `proposal_id=0` 代表初始条款。其余记录对应提案，只有链上 applied 为真才计入历史，生效版本为 baseVersion + 1。当前版本、金额和截止时间以 getTerms 为准。历史摘要没有对应原文时，页面保留可用的链上信息。

## 交付、返工与争议

部署前执行 `uv run --locked alembic upgrade head`，新增 `0008_activity_bindings`。沿用已部署合约，无需重新部署。

- 先创建内容草稿，再发送钱包交易。确认版本时传入 `activity: {registry, project_id, milestone_id}` 和交易哈希。后端核对链、合约、发送者、角色、方法、参数和事件。同一绑定可重试，重试无需二次交易。
- `delivery` 和 `evidence` 的说明、链接、备注按 ABI 编码计算摘要，与 Delivered 或 EvidenceSubmitted 核对。`rework` 和 `approval` 绑定交易指定的原交付摘要。`ruling` 绑定 RulingIssued 及同笔交易的 Settled 事件，双方金额按 wei 字符串返回。返工意见和裁决说明仅保存在链下，合约没有记录这两种说明的摘要。
- `GET /api/content/activity` 与条款查询使用相同的四个参数。服务端实时检查参与方权限，只返回已确认的绑定，按区块和交易位置排序。交付版本号按已归档交付排序生成。没有同步原文的历史交易不会自动补录。

## 项目时间线

在 `backend/` 执行 `uv run --locked alembic upgrade head`。迁移 `0010_timeline_sync` 会保留已有索引和游标。已有 CLI 游标的部署可直接续跑，发布工作流会通过 Sepolia RPC 查询 ProjectRegistry 首次出现代码的区块，写入 `deployment.json` 的 `deploymentBlock`，并在部署 Render 前自动覆盖为当前 Registry 的映射。重复部署旧合约需要 RPC 支持查询对应的历史状态。首次本地运行时，在 `backend/.env` 设置 `TIMELINE_START_BLOCKS`，值为 JSON 对象。键是当前网络的 ProjectRegistry 地址，值是十进制部署区块号。下面仅为格式示例，部署时请替换两项。

```dotenv
TIMELINE_START_BLOCKS={"0x1111111111111111111111111111111111111111":12345678}
```

无需常驻 Worker 或定时任务。只有客户、服务方和指定仲裁员可以读取时间线及已绑定原文。每次请求先实时核对权限，默认首页请求返回已索引的记录，再由 FastAPI BackgroundTasks 增量同步 finalized 日志。客户端不能指定扫描起点。没有配置且没有游标的部署返回 `unconfigured`，不发起扫描。

- 同一网络和 Registry 的所有项目共用数据库租约。每个任务最多处理 3 批、每批 1000 个区块。每次提交同步进度时原子续租，异常退出后租约在 120 秒内过期。任务结束后冷却 30 秒。
- `sync_state` 为 `running` 时，前端以 `refresh=false` 有限次数回读首页，完成后自动更新。状态查询和 `before` 翻页都不会启动新任务。离开页面后停止回读。新交易需等待链上最终确认，再访问或刷新时间线。
- `partial` 表示仍有积压，`failed` 表示本轮同步失败。保留上次成功提交的游标与数据，等待 `retry_in` 秒后再刷新即可继续。交易参数仍由实时链上状态决定。
- 首次同步历史较多时，可用 CLI 一次性预热。当 RPC 返回明确的 `up to a 10 block range` 等范围限制时，索引器会按提示的区块数拆分请求，后续批次复用该上限。每 20 个分片或批次结束时提交已完成区间。未识别的范围限制可手动减小 `--batch-size`。仅在调试持续同步时使用 `--follow`。
- 单个索引任务的 RPC 请求间隔至少 150 毫秒。遇到限流、超时或临时服务错误，按 1、2、4 秒间隔最多重试 3 次。超过次数后保留最后成功提交的进度。历史已裁剪等错误不会跳过区块。

```bash
uv run --locked python -m app.index_events --registry "$REGISTRY" --start-block "$DEPLOY_BLOCK"
```

已有游标优先于环境变量。若要更改起始区块或重建，请在上面的命令追加 `--rebuild`，并同步修改配置。重建会清空该网络和 Registry 的时间线及游标，保留链下原文和其他部署的索引。

### 资金中心

部署前执行 `uv run --locked alembic upgrade head`。迁移 `0011_fund_entries` 保留项目时间线和已有游标。首次同步从原部署起始区块回填资金记录。时间线和资金中心共用同步任务，已有时间线不会重复写入。大范围回填可运行上面的索引 CLI，无需 `--rebuild`。

登录后，以下 GET 接口均需传入 `registry`，服务端从会话确定钱包地址。金额为以 Wei 为单位的十进制字符串。

- `/api/funds/summary` 返回累计结算入账和累计已提现金额。
- `/api/funds/transactions` 可按 `kind`、`project_id` 筛选。类型包括 approval、award、refund 和 withdrawal。
- `/api/funds/withdrawals` 只返回提款。提款以合约 Withdrawal 事件的账户为准，可跨项目合并，项目和里程碑编号为空。

列表支持时间戳区间 `[since, until)` 和 `before` 游标分页。历史记录仅含最终确认的区块，同步进度见 `indexed_through` 和 `sync_state`。轮询和翻页传 `refresh=false`。可提现余额由前端直接向合约查询。

### 恢复已广播的里程碑和变更单

先从访问日志按草稿 ID 检查是否收到 `POST /api/content/versions/{id}/confirm`。有请求时检查响应码和回执，无请求时核对钱包广播记录和前端待同步队列。缺少日志不能证明前端未发送。不要重复发起链上交易。

旧浏览器记录丢失时，由原作者登录后调用 `POST /api/content/terms/recover?content_hash=<草稿摘要>`，请求体与确认接口一致，包含 `chain_id`、`contract_address`、已上链的 `tx_hash` 和 `terms`（含 `registry`、`project_id`）。变更单使用变更管理合约地址。仅当作者、网络、合约、类型、摘要唯一匹配草稿且通过交易与事件核验时才绑定。相同交易可重试。多份匹配时保留草稿，需先核实原始草稿 ID。Type 4 转发创建里程碑需要 RPC 支持回执区块的历史状态读取。
