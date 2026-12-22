# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Read first

Read `specs/mission.md`, `specs/tech-stack.md` and `specs/roadmap.md` before any work.

## Git: never push

Never run `git push` or `gh pr create`. The user does all pushing and PRs.

## Project status

Tennis Journal is a small student project (IT 502 course). Users log their tennis matches and manage them with basic CRUD. The repo is spec-first, and `specs/` is the source of truth:

- `specs/mission.md`: purpose, the match status rule, and non-goals
- `specs/tech-stack.md`: the fixed stack, data model, API table, frontend rules, project layout, env files, and test requirements
- `specs/roadmap.md`: 9 small phases (1–5 are the MVP, 6–9 are n8n, RAG, MCP and Terraform)

No application code exists yet. Build one roadmap phase at a time, in order, and keep each phase demoable. If an implementation needs to differ from the specs, update the spec in the same change.

## Commands (once phase 1 exists)

```bash
cp .env.example .env && docker compose up -d        # PostgreSQL (+ test DB via db/init.sql)

cd backend && source .venv/bin/activate
alembic upgrade head                                 # apply migrations
alembic revision --autogenerate -m "msg"             # new migration after model change
uvicorn app.main:app --reload                        # API on :8000, Swagger at /docs
pytest                                               # all tests (needs DB running)
pytest tests/test_matches.py::test_name -v           # single test

cd frontend && npm run dev                           # Vite on :5173
```

## Architecture and invariants

- **Backend** (`backend/app/`): FastAPI routers (`routers/auth.py`, `routers/matches.py`) sit on top of SQLAlchemy models, Pydantic schemas and `security.py`. `security.py` handles bcrypt, JWT and the `get_current_user` dependency. Settings come from env through `config.py`, and the schema is managed only with Alembic.
- **Ownership:** every match query filters by `current_user.id`. Another user's match returns **404**, not 403.
- **Status rule:** the server derives `status` from `score`: `played` if there is a score, `planned` if not. Clients never send `status`, and clearing the score turns the match back into `planned`.
- **Frontend** (`frontend/src/`): every HTTP call goes through `services/api.js`, which adds the bearer token, parses JSON and throws with the server's `detail`. Zustand stores (`authStore`, `matchStore`) call `api.js`, and pages call the stores. A 401 anywhere logs the user out and redirects to `/login`.
- **Tests** run against `TEST_DATABASE_URL`, a separate `tennis_journal_test` database. `conftest.py` must refuse to run if it equals `DATABASE_URL`.

## Scope limits (do not exceed)

- Only two main tables, `users` and `matches`, and three screens: login/register, match list, and add/edit match.
- Email + password auth only. No roles, teams, sharing, password reset or refresh tokens.
- Mobile-first CSS: base styles target about 360px, with `min-width` media queries for larger screens. Every data screen has loading, error and empty states.
- Don't add libraries beyond those listed in `specs/tech-stack.md` without asking.
