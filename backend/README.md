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
  schemas/
    user.py               # 用户资料模型
    auth.py               # 认证请求与响应模型
  routes/
    router.py             # 汇总路由，统一 /api 前缀
    auth/
      router.py           # 参数、Origin 校验、响应和缓存头
      dependencies.py     # Origin 校验与 Bearer token 提取
      service.py          # 签名认证、用户注册、刷新及会话撤销
    system/
      router.py           # /health 和 /ready 路由
      service.py          # 健康状态与数据库就绪检查
  utils/jwt_session.py    # JWT 签发、解析和会话声明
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

测试默认使用内存 SQLite；CI 设置 `MILELOCK_TEST_MYSQL=1` 时，认证测试使用临时 MySQL。

## 数据库表

当前应用使用 `users`（用户资料）、`wallet_challenges`（钱包登录挑战）、
`auth_sessions`（JWT 刷新和撤销会话）三张表，另有 Alembic 管理的 `alembic_version`。

`0003_remove_wallet_sessions` 迁移删除旧版 Cookie 认证遗留的 `wallet_sessions`。
通过 `uv run --locked alembic upgrade head` 应用；用户资料和 JWT 会话保留。
回滚到 `0002_jwt_user_accounts` 只恢复旧表结构及索引，不恢复已删除的旧会话数据。
