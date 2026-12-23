# Phase 1: Constitution and skeleton — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run (23 Dec 2026). Python 3.12 and
Node 22 were checked in `python:3.12-slim` and `node:22` containers.
The 360px/desktop check and the green CI run were confirmed by the user.

## Spec and constitution

- [x] `requirements.md`, `plan.md` and `validation.md` exist and match what
      was built.
- [x] `tech-stack.md` reflects the phase's decisions (port 5433, 503 health
      response, `@vitejs/plugin-react` and `@testing-library/dom`).
- [x] Every task group in `plan.md` is one commit on the branch.

## Database

- [x] `cp .env.example .env && docker compose up -d` starts the `db`
      container and it becomes healthy.
- [x] The database is reachable on host port 5433, and a local PostgreSQL
      on 5432 keeps working.
- [x] Both `tennis_journal` and `tennis_journal_test` exist.

## Backend

- [x] `pip install -r requirements.txt` works on Python 3.12, and every
      dependency is pinned with `==`.
- [x] `uvicorn app.main:app --reload` starts; `/docs` opens.
- [x] `curl localhost:8000/api/health` returns 200 `{"status":"ok"}`.
- [x] With the database stopped, it returns 503
      `{"detail":"Database unavailable"}`.
- [x] A request from `http://localhost:5173` gets the CORS header; a request
      from another origin does not. `*` is never used.
- [x] `alembic upgrade head` runs cleanly (no revisions yet).
- [x] `pytest` passes: health 200 and 503, CORS allowed and refused, the
      test database guard.
- [x] Running `pytest` with `TEST_DATABASE_URL` unset or equal to
      `DATABASE_URL` stops before any test runs.

## Frontend

- [x] `npm ci`, `npm test` and `npm run build` pass.
- [x] `package.json` holds only the libraries in `tech-stack.md` (no ESLint,
      no axios, no UI framework).
- [x] All HTTP calls are in `src/services/api.js`.
- [x] Tests pass for `api.js` (JSON, `detail` error, generic error, network
      error) and for `HealthPage` (loading, ok, error).
- [x] With the backend running, `http://localhost:5173` shows "API: ok"; with
      the backend stopped, it shows an error message.
- [x] The page works at 360px wide and on desktop.

## CI

- [x] `.github/workflows/ci.yml` runs on pull requests and pushes to `main`,
      with Python 3.12, Node 22 and a PostgreSQL service.
- [x] CI is green on the phase 1 pull request.

## README and repo hygiene

- [x] The README covers prerequisites, the port 5433 note, running the
      database, backend and frontend, and running the tests.
- [x] A fresh clone, set up by following the README alone, shows "API: ok"
      and passes all tests.
- [x] `git ls-files` shows no `.env`, `node_modules`, `.venv` or build
      output.

## Demo

- [x] `docker compose up -d`, start the backend and the frontend; the page
      shows "API: ok".
- [x] Open the pull request and watch CI go green.
