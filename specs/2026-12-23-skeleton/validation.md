# Phase 1: Constitution and skeleton — validation

The branch can be merged only when every box is checked.

## Spec and constitution

- [ ] `requirements.md`, `plan.md` and `validation.md` exist and match what
      was built.
- [ ] `tech-stack.md` reflects the phase's decisions (port 5433, 503 health
      response, `@vitejs/plugin-react` and `@testing-library/dom`).
- [ ] Every task group in `plan.md` is one commit on the branch.

## Database

- [ ] `cp .env.example .env && docker compose up -d` starts the `db`
      container and it becomes healthy.
- [ ] The database is reachable on host port 5433, and a local PostgreSQL
      on 5432 keeps working.
- [ ] Both `tennis_journal` and `tennis_journal_test` exist.

## Backend

- [ ] `pip install -r requirements.txt` works on Python 3.12, and every
      dependency is pinned with `==`.
- [ ] `uvicorn app.main:app --reload` starts; `/docs` opens.
- [ ] `curl localhost:8000/api/health` returns 200 `{"status":"ok"}`.
- [ ] With the database stopped, it returns 503
      `{"detail":"Database unavailable"}`.
- [ ] A request from `http://localhost:5173` gets the CORS header; a request
      from another origin does not. `*` is never used.
- [ ] `alembic upgrade head` runs cleanly (no revisions yet).
- [ ] `pytest` passes: health 200 and 503, CORS allowed and refused, the
      test database guard.
- [ ] Running `pytest` with `TEST_DATABASE_URL` unset or equal to
      `DATABASE_URL` stops before any test runs.

## Frontend

- [ ] `npm ci`, `npm test` and `npm run build` pass.
- [ ] `package.json` holds only the libraries in `tech-stack.md` (no ESLint,
      no axios, no UI framework).
- [ ] All HTTP calls are in `src/services/api.js`.
- [ ] Tests pass for `api.js` (JSON, `detail` error, generic error, network
      error) and for `HealthPage` (loading, ok, error).
- [ ] With the backend running, `http://localhost:5173` shows "API: ok"; with
      the backend stopped, it shows an error message.
- [ ] The page works at 360px wide and on desktop.

## CI

- [ ] `.github/workflows/ci.yml` runs on pull requests and pushes to `main`,
      with Python 3.12, Node 22 and a PostgreSQL service.
- [ ] CI is green on the phase 1 pull request.

## README and repo hygiene

- [ ] The README covers prerequisites, the port 5433 note, running the
      database, backend and frontend, and running the tests.
- [ ] A fresh clone, set up by following the README alone, shows "API: ok"
      and passes all tests.
- [ ] `git ls-files` shows no `.env`, `node_modules`, `.venv` or build
      output.

## Demo

- [ ] `docker compose up -d`, start the backend and the frontend; the page
      shows "API: ok".
- [ ] Open the pull request and watch CI go green.
