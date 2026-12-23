# Phase 1: Constitution and skeleton — requirements

Branch: `phase-01-skeleton` · Started: 23 Dec 2026 · Target: 25 Dec 2026

## Goal

The backend, the React app and PostgreSQL run locally, and CI runs the tests
on every pull request and push to `main`. No features yet.

## Scope

1. **Database (Docker):** `docker-compose.yml` with one `db` service
   (`pgvector/pgvector:pg17`), a named volume, and `db/init.sql`, which
   creates the `tennis_journal_test` database on first start. Credentials
   come from the root `.env` (see `.env.example`).
2. **Backend (`backend/`):**
   - `app/config.py`: settings from env through `pydantic-settings`
     (`APP_ENV`, `DATABASE_URL`, `TEST_DATABASE_URL`, `CORS_ORIGINS`).
   - `app/database.py`: engine, session factory, `get_db` dependency and the
     declarative `Base` (no models yet).
   - `app/main.py`: the FastAPI app, CORS limited to `CORS_ORIGINS`, and the
     health router.
   - `app/routers/health.py`: `GET /api/health`, which runs `SELECT 1`.
     It returns `200 {"status": "ok"}` when the database answers and
     `503 {"detail": "Database unavailable"}` when it does not.
   - Alembic initialised in `backend/alembic/`, reading `DATABASE_URL` from
     the settings and `Base.metadata` as its target. No revisions yet.
   - `requirements.txt` with exact pins, and `backend/.env.example`.
   - `tests/conftest.py`: a `TestClient` whose `get_db` uses
     `TEST_DATABASE_URL`, and a guard that stops the test run if
     `TEST_DATABASE_URL` is missing or equal to `DATABASE_URL`.
3. **Frontend (`frontend/`):**
   - Vite + React (JavaScript) with React Router.
   - `src/services/api.js`: the only place that calls `fetch`. It prefixes
     `VITE_API_URL`, parses JSON, and throws an `Error` with the server's
     `detail` (or a generic message when there is none or the network
     fails). The bearer token and the 401 handler come in phase 3.
   - `src/pages/HealthPage.jsx` at `/`: calls `/health` through `api.js` and
     shows a loading state ("Checking API…"), then "API: ok", or an error
     message.
   - `src/styles.css`: a minimal mobile-first base (360px first, a
     `min-width` media query for larger screens).
   - Vitest with jsdom and React Testing Library; `frontend/.env.example`.
4. **CI:** `.github/workflows/ci.yml` runs on every pull request and every
   push to `main`: a backend job with a PostgreSQL service and `pytest`, and
   a frontend job with `npm ci && npm test && npm run build`.
5. **README:** prerequisites and how to start the database, backend and
   frontend and run the tests.
6. **Tests:**
   - backend: health returns 200 with a working database and 503 when the
     database fails; CORS allows the configured origin and not others; the
     conftest guard refuses a missing or equal test database URL.
   - frontend: `api.js` returns parsed JSON, throws with the server's
     `detail`, and throws a readable error on a network failure; the health
     page shows the loading state, "API: ok" on success and an error on
     failure.

## Out of scope

- Any table, model or migration revision (phase 2).
- Auth, the token in `api.js`, the 401 handler and the nav bar (phase 3).
- Zustand stores (they arrive with their first use in phase 3).
- Running the backend or frontend in Docker, Dockerfiles, deployment (phase 9).
- n8n (phase 6), linters and formatters.

## Decisions

- **Host port 5433 for the Docker database.** Port 5432 is often taken by a
  local PostgreSQL (Homebrew here). Compose publishes
  `${POSTGRES_PORT:-5433}:5432`, so it can be changed in the root `.env`.
  `DATABASE_URL` and `TEST_DATABASE_URL` in `backend/.env.example` use 5433.
  Inside CI the service uses the standard 5432. `tech-stack.md` is updated.
- **The health check pings the database** so the phase 9 deploy check proves
  the whole stack is up. It returns 503 when the database does not answer
  (`tech-stack.md` API table updated). Because of this, backend tests need
  PostgreSQL from phase 1 on.
- **Tests use the test database from phase 1.** The guard against using
  `DATABASE_URL` is added now, together with the `get_db` override. Phase 2
  adds table creation and cleanup to the same `conftest.py`.
- **CI versions:** Python 3.12 and Node 22, the minimums promised in
  `tech-stack.md`. Local development may use newer versions (3.13, 24).
- **Exact pins:** `requirements.txt` uses `==`. The frontend is pinned by
  `package-lock.json`. Latest releases on 23 Dec 2026, used unless one fails
  on Python 3.12 or Node 22:
  - backend: fastapi 0.168.4, uvicorn[standard] 0.58.0, sqlalchemy 2.1.10,
    psycopg[binary] 3.3.10, alembic 1.20.1, pydantic-settings 2.16.4,
    email-validator 2.4.0, bcrypt 5.1.0, pyjwt 2.15.1, pytest 9.2.0,
    httpx 0.29.0
  - frontend: react / react-dom 19.3.1, react-router-dom 7.18.8,
    vite 8.4.5, @vitejs/plugin-react 6.4.0, vitest 5.1.2, jsdom 31.3.0,
    @testing-library/react 16.3.3, @testing-library/dom 10.4.2,
    @testing-library/jest-dom 8.0.0
- **All phase 1 backend libraries are installed now**, as listed in
  `tech-stack.md` (including `bcrypt`, `pyjwt` and `email-validator`, which
  are first used in phase 3), so `requirements.txt` does not change shape
  between phases.
- **Zustand is installed in phase 3**, when `authStore` is its first user.
- **No linter.** The current Vite template (create-vite 9.4) ships `oxlint`
  instead of ESLint, plus `@types/react` and `@types/react-dom`. All of them
  are left out, together with the template's logos and demo assets, to keep
  the frontend to the libraries in `tech-stack.md`.
- **Two dev dependencies added to `tech-stack.md`:** `@vitejs/plugin-react`
  (required by Vite for React) and `@testing-library/dom` (a required peer
  dependency of `@testing-library/react`).
- **`api.js` base URL:** `import.meta.env.VITE_API_URL`, falling back to
  `/api` when unset (which is also the production value in phase 9).
- **CORS_ORIGINS** is a comma-separated string, split into a list in
  `config.py`. Never `*`.
- **`backend/.env.example` holds only what phase 1 reads.** `JWT_SECRET`
  and `JWT_EXPIRE_MINUTES` are added in phase 3, where they are first used
  (`tech-stack.md` marks them as phase 3).
- **HealthPage is a placeholder.** It calls `api.js` directly because there
  are no stores yet (pages call stores from phase 3 on). Phase 3 replaces
  `/` with the protected home page and removes it.
- **`.gitignore`** gets `node_modules/`. The existing Python rules already
  ignore `dist/` (the frontend build output), `.env` and `.venv`.
