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
      router.py           # 项目资料读写
      service.py          # 链上角色校验与资料持久化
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

迁移到 `0009_project_event_index` 后，为每个部署运行独立的同步任务。在 `backend/` 目录执行，`REGISTRY` 是部署清单中的 ProjectRegistry 地址，`DEPLOY_BLOCK` 是其部署交易所在区块。

```bash
uv run --locked alembic upgrade head
uv run --locked python -m app.index_events --registry "$REGISTRY" --start-block "$DEPLOY_BLOCK" --follow
```

省略 `--follow` 时，同步到当前已最终确认的区块后退出。任务将日志与下一个区块游标一起写入 MySQL，重启可使用相同参数继续。RPC 限制查询跨度时，用 `--batch-size` 缩小范围。需要从链上重建时，在相同命令追加 `--rebuild`。这会清空该网络和 Registry 的时间线索引并从起始区块重新扫描，保留链下原文和其他部署的索引。

工作台的时间线按区块和日志索引由新到旧查询，显示同步到的区块。由于只索引已最终确认的日志，新交易可能延迟出现。仅项目客户、服务方和指定仲裁员可查询时间线及已绑定原文。合约状态和交易参数仍由工作台现有的链上读取流程决定。
