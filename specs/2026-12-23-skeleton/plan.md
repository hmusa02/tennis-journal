# Phase 1: Constitution and skeleton — plan

Each task group ends in exactly one local commit. Nothing is pushed by
Claude; the user pushes and opens the pull request.

## 0. Phase spec

- Write `requirements.md`, `plan.md` and `validation.md` in this folder.
- Update `tech-stack.md` for the decisions: Docker host port 5433, the 503
  health response, and the two extra frontend dev dependencies.

Commit: `Add phase 1 skeleton spec`

## 1. Docker database

- `.env.example` (repo root): `POSTGRES_USER`, `POSTGRES_PASSWORD`,
  `POSTGRES_DB`, `POSTGRES_PORT=5433`.
- `docker-compose.yml`: service `db` from `pgvector/pgvector:pg17`, port
  `${POSTGRES_PORT:-5433}:5432`, named volume, `db/init.sql` mounted into
  `/docker-entrypoint-initdb.d/`, and a `pg_isready` healthcheck.
- `db/init.sql`: `CREATE DATABASE tennis_journal_test;`
- `.gitignore`: add `node_modules/` (`dist/` is already ignored).
- Check: `docker compose up -d`, the container becomes healthy, and
  `psql -h localhost -p 5433` lists `tennis_journal` and
  `tennis_journal_test`.

Commit: `Add Docker Compose PostgreSQL with test database`

## 2. Backend app and health endpoint

- `backend/requirements.txt` (exact pins), `backend/.env.example`.
- `app/__init__.py`, `app/config.py`, `app/database.py`, `app/main.py`,
  `app/routers/__init__.py`, `app/routers/health.py`.
- `tests/conftest.py`: the test database guard and a `client` fixture that
  overrides `get_db` with a session on `TEST_DATABASE_URL`.
- Tests (`tests/test_health.py`, `tests/test_cors.py`,
  `tests/test_conftest_guard.py`):
  - `GET /api/health` → 200 `{"status": "ok"}`
  - with a `get_db` override that raises `OperationalError` → 503 with
    `{"detail": "Database unavailable"}`
  - a preflight from `http://localhost:5173` gets
    `Access-Control-Allow-Origin`; one from another origin does not
  - the guard raises when `TEST_DATABASE_URL` is missing or equals
    `DATABASE_URL`, and passes when they differ
- Check: `pytest` passes; `uvicorn app.main:app --reload` and
  `curl localhost:8000/api/health` returns `{"status":"ok"}`; with the
  database stopped it returns 503.

Commit: `Add FastAPI skeleton with database health check`

## 3. Alembic

- `alembic init alembic` in `backend/`; `alembic/env.py` takes the URL from
  `settings.database_url` and `target_metadata = Base.metadata`;
  `alembic.ini` holds no URL. A caller (the tests) may set `sqlalchemy.url`
  on the Alembic config, which then wins over `DATABASE_URL`.
- Test (`tests/test_alembic.py`): `upgrade head` and `downgrade base` run
  against `TEST_DATABASE_URL`.
- Check: `alembic upgrade head` and `alembic current` run without errors
  against the dev database (no revisions yet).

Commit: `Initialise Alembic`

## 4. Frontend app and health page

- Scaffold Vite + React (JavaScript) in `frontend/`, remove ESLint, the demo
  assets and the template CSS; add `react-router-dom`, `vitest`, `jsdom`,
  `@testing-library/react`, `@testing-library/dom`,
  `@testing-library/jest-dom`.
- `package.json` scripts: `dev`, `build`, `preview`, `test` (`vitest run`).
- `vite.config.js` with the Vitest config (jsdom, setup file with
  jest-dom).
- `src/main.jsx` (BrowserRouter), `src/App.jsx` (routes: `/` →
  `HealthPage`), `src/services/api.js`, `src/pages/HealthPage.jsx`,
  `src/styles.css`, `frontend/.env.example`.
- Tests (`fetch` mocked with `vi.fn`, no extra library):
  - `src/services/api.test.js`: returns parsed JSON and calls
    `VITE_API_URL + path`; throws with `detail` on a non-2xx response;
    throws a generic message when the body has no `detail`; throws a
    readable error when `fetch` rejects
  - `src/pages/HealthPage.test.jsx`: shows "Checking API…" while loading,
    "API: ok" on success, and an error message on failure
- Check: `npm test` and `npm run build` pass; with the backend running,
  `npm run dev` shows "API: ok" at `http://localhost:5173`, and an error
  when the backend is stopped.

Commit: `Add Vite React skeleton with health page`

## 5. CI

- `.github/workflows/ci.yml`, on `pull_request` and `push` to `main`:
  - `backend` job: Python 3.12, a `pgvector/pgvector:pg17` service with a
    health check, `POSTGRES_DB=tennis_journal_test`; env `APP_ENV=test`,
    `DATABASE_URL` (the dev database name, different from the test one so
    the guard passes), `TEST_DATABASE_URL`, `CORS_ORIGINS`; pip cache;
    `pip install -r requirements.txt` and `pytest`.
  - `frontend` job: Node 22, npm cache, `npm ci`, `npm test`,
    `npm run build`.
- Check: the workflow file parses; it goes green on the user's pull request.

Commit: `Add CI workflow for backend and frontend tests`

## 6. README

- What the project is, prerequisites (Docker, Python 3.12+, Node 22+), the
  host port 5433 note, the step-by-step local run (database, backend,
  frontend), and how to run the tests.
- Check: follow the README from a fresh clone of the branch into a
  scratch directory, end to end.

Commit: `Add README with local setup and test instructions`
