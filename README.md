# MileLock

**English** · [简体中文](README.zh-CN.md)

*Milestone Escrow with Change Orders and Dispute Resolution*

MileLock is a course project that helps small businesses and freelancers manage milestone payments through escrow. Clients fund each milestone in advance and release payment when they approve the work. Both parties can agree to changes in scope, price, or deadlines. If a dispute arises, the arbitrator they selected at the start of the project decides how to distribute the funds.

See the [project overview](docs/PROJECT.md) for the full scope.

| Directory | Contents |
| --- | --- |
| `backend/` | Python 3.12, uv, FastAPI, SQLAlchemy, Alembic, and Ruff |
| `frontend/` | Vue 3 single-page app with Vue Router, Vite, TDesign Vue Next, ESLint, and Prettier |
| `contracts/` | Four Solidity contracts deployable through Remix and Foundry tests for the escrow workflows |

## Local development

Run the backend and frontend in separate terminals. The frontend requires Node.js 22.x starting at 22.13, or Node.js 24 or later.

### Backend

Create a MySQL database and user before running the migrations. Both the API and Alembic read their settings from `backend/.env`.

```bash
cd backend
uv sync --locked
cp .env.example .env # Set the MySQL credentials and AUTH_JWT_SECRET in .env before continuing
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Open the [FastAPI documentation](http://127.0.0.1:8000/docs) to explore the API. Use `GET /api/health` to check the API and `GET /api/ready` to check database connectivity when MySQL is configured.

See the [backend guide](backend/README.md) for the directory structure and module responsibilities.

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

The default frontend URL is [http://localhost:5173](http://localhost:5173). If you use a different host or port, update `AUTH_ORIGIN` in `backend/.env` to match.

## Code checks

Run these commands from the repository root.

```bash
(cd backend && uv run ruff check . && uv run ruff format --check .)
(cd frontend && npm test && npm run lint && npm run format:check && npm run build)
(cd contracts && forge test)
```

To format the code, run `uv run ruff format .` in `backend/` or `npm run format` in `frontend/`. Foundry is only required for local contract tests. Remix deployment requires a single Solidity file.

## Releases and deployment

Follow the [deployment guide](docs/DEPLOYMENT.md) to configure GitHub Actions, Sepolia, Cloudflare Workers, and Render. You can also connect Remix to MetaMask to interact with contracts already deployed on Sepolia.
