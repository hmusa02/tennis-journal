# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Read first

Read `specs/mission.md`, `specs/tech-stack.md` and `specs/roadmap.md` before any work. When working on a phase, also read its spec folder `specs/YYYY-MM-DD-<name>/`.

## Git: never push

Never run `git push` or `gh pr create`. Commit locally only; the user does all pushing and PRs.

## Project status

Tennis Journal is a small student project (IT 502 course). Players log their tennis matches with opponents, courts and tags, get n8n reminder emails, ask questions about their notes (RAG), and can use the journal through an MCP server. **Deadline: 10 January 2027, fully working, tested and deployed.** The repo is spec-first, and `specs/` is the source of truth:

- `specs/mission.md`: purpose, the match status rule, non-goals and success criteria
- `specs/tech-stack.md`: the fixed stack, the six-table data model, API table, RAG, n8n, MCP and deployment design, frontend rules, project layout, env files and test requirements
- `specs/roadmap.md`: exactly 10 phases with branch names and target dates
- `specs/YYYY-MM-DD-<name>/`: one folder per phase, written at the start of that phase (date = phase start day, `<name>` = branch name without `phase-NN-`), with three files:
  - `requirements.md`: scope, out of scope, decisions
  - `plan.md`: numbered task groups, each ending in exactly one commit
  - `validation.md`: the checklist that decides whether the branch can be merged

**Current state:** phases 1 to 8 are done; the Status column in `specs/roadmap.md` is the up-to-date list.

- **Exists:** PostgreSQL in Docker with the six tables, migrations and seed data; the backend with auth and full CRUD for opponents, courts, tags and matches; CI; a React app with login and the pages to list, add, edit and delete matches, opponents, courts and tags; the protected reminder endpoint and the n8n workflow in `automations/match-reminder.json`; the MCP server in `mcp_server/` with four tools; the Ask page with `POST /api/ask`.
- **Not built yet:** deployment (phase 9). Where this file or `specs/tech-stack.md` describes it, it is the design, not existing code.

When a phase is finished, update this section in its last commit.

Work one phase at a time, in order, and never merge two phases into one. For each phase: branch `phase-NN-<name>` from an up-to-date `main`, write the phase spec folder first (its own commit), then work through `plan.md` one task group at a time, with tests, one local commit per group. The branch is ready to merge only when every item in `validation.md` is checked. Keep every phase as simple as its requirement allows. If an implementation needs to differ from the specs, update the spec in the same change.

## Commands

```bash
cp .env.example .env && docker compose up -d        # PostgreSQL (+ test DB via db/init.sql)
docker compose --profile n8n up -d                   # also n8n on :5678 (uses the external volume n8n_data)

cd backend && source .venv/bin/activate
alembic upgrade head                                 # apply migrations
alembic revision --autogenerate -m "msg"             # new migration after model change
python -m app.seed                                   # dev seed data (refuses in production)
uvicorn app.main:app --reload                        # API on :8000, Swagger at /docs
pytest                                               # all tests (needs DB running)
pytest tests/test_matches.py::test_name -v           # single test

cd frontend && npm run dev                           # Vite on :5173
cd frontend && npm test                              # Vitest

cd mcp_server && .venv/bin/python -m pytest          # MCP tests (own .venv; no DB or API needed)
cd infra && terraform plan                           # Render infrastructure (from phase 9); only the user runs apply
```

## Architecture and invariants

- **Backend** (`backend/app/`): FastAPI routers (`auth`, `opponents`, `courts`, `tags`, `matches`, `reminders`, `ask`) sit on top of Pydantic schemas, `security.py`, SQLAlchemy models and, from phase 4, a services layer (`services/`). Services hold the business logic: they take the session and `user_id`, never import FastAPI, and raise errors that `main.py` turns into 404, 409 and 422, and for `ask` 429, 502 and 503. New routers only call one service function per request. `security.py` handles bcrypt, JWT and the `get_current_user` dependency. Settings come from env through `config.py`, and the schema is managed only with Alembic.
- **Data model:** exactly six tables: `users`, `opponents`, `courts`, `matches`, `tags`, `match_tags`. Opponents, courts and tags belong to a user.
- **Ownership:** every query on opponents, courts, tags and matches filters by `current_user.id`. Another user's row returns **404**, not 403. Another user's ids in a request body return **422**. The one exception is `services/reminders.py`: it reads tomorrow's planned matches of all users, only for the `X-API-Key` of n8n, and never returns notes.
- **Status rule:** the server derives `status` from `score`: `played` if there is a score, `planned` if not. Clients never send `status`, and clearing the score turns the match back into `planned`.
- **Logout** is client-side (delete the token). There is no server logout endpoint.
- **RAG:** `services/ask.py` does a PostgreSQL full-text search over notes, opponent, court, surface, tags and result, filtered by user, with the words joined by OR. Claude answers from the 5 best matches, which are returned as sources. Nothing found means no call. No embeddings, no pgvector, no extra table. The result (won or lost) is derived from the score by `match_result`, with the player's games first.
- **Question limit:** `users.ask_date` and `ask_count` hold the daily count. One `UPDATE` checks and counts, and it is committed before Claude is called.
- **MCP server** (`mcp_server/`): `server.py` has the four tools, `api_client.py` the login, requests and errors, `config.py` the `TJ_*` settings. It only calls the REST API, never the database. Every expected failure is raised as `ToolError`, because the SDK hides the text of any other exception. An unclear write is never repeated. `add_match` takes names, not ids. stdout belongs to the MCP protocol, so never print there.
- **Anthropic:** only `claude.py` uses the SDK, behind the dependency `get_ask_claude`, which gives `None` without a key. Every failure is a `ClaudeError`, and the log gets only its type and status. Tests empty the key, use fakes, and never call real APIs, SMTP or n8n.
- **Frontend** (`frontend/src/`): every HTTP call goes through `services/api.js`, which adds the bearer token, parses JSON and throws with the server's `detail`. Zustand stores call `api.js`, and pages call the stores. The four list stores share `stores/createListStore.js`, which reloads the list after each change and empties it when the token changes. Forms use `useSave.js` for saving and field errors, and opponents, courts and tags share `components/ListPage.jsx`. A 401 anywhere logs the user out and redirects to `/login`.
- **Tests** run against `TEST_DATABASE_URL`, a separate `tennis_journal_test` database. `conftest.py` must refuse to run if it equals `DATABASE_URL`. CI runs all tests on every pull request.
- **Deployment** (phase 9, not before 3 January 2027): Render free tier, created with Terraform in `infra/`: PostgreSQL, the API as a web service and React as a static site. `terraform apply` runs only on the user's laptop. Render's auto-deploy is off; GitHub Actions tests every pull request, and on every merge to `main` tests, deploys that exact commit and checks `/api/health`.
- **Free tier:** the API sleeps after 15 minutes and takes about a minute to wake up, so every client needs a long timeout. The database expires 30 days after it is created.
- **n8n and the MCP server** are never deployed. They run on the user's Mac and call the public API URL.

## Scope limits (do not exceed)

- Six tables and the pages listed in `specs/tech-stack.md`. Nothing beyond the 10 roadmap phases.
- Email + password auth only. No roles, teams, sharing, password reset or refresh tokens.
- Mobile-first CSS: base styles target about 360px, with `min-width` media queries for larger screens. Every data screen has loading, error and empty states.
- No secrets in git: `.env`, `*.tfvars`, `*.tfstate` and n8n credentials stay out of the repo (phase 9 adds the Terraform files to `.gitignore` first). Seed data never goes to production.
- Don't add libraries beyond those listed in `specs/tech-stack.md` without asking.
