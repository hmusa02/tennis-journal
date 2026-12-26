# Roadmap

Ten phases, built in order. Each phase is as small as its requirement
allows and ends with a short demo. Phases are never merged into one.

**Deadline: 10 January 2027.** By then the app is fully working, tested and
deployed (see the success criteria in [mission.md](mission.md)).

## How each phase is run

1. Start a branch `phase-NN-<name>` from an up-to-date `main`.
2. Write the phase spec first, as the branch's first commit. It is a folder
   `specs/YYYY-MM-DD-<name>/`, where the date is the day the phase starts
   and `<name>` is the branch name without `phase-NN-` (for example
   `specs/2026-12-24-skeleton/`). It holds three files:
   - `requirements.md`: scope, out of scope, and decisions (including
     the ones this roadmap leaves open, such as exact versions or models)
   - `plan.md`: numbered task groups, each ending in exactly one commit
   - `validation.md`: the checklist that decides whether the branch can be
     merged: tests, demo steps and README checks
   If the phase changes something in `mission.md` or `tech-stack.md`, update
   them in the same branch.
3. Work through `plan.md` one task group at a time, with tests, one local
   commit per group.
4. The user pushes the branch and opens the pull request. CI must pass
   before merge (from phase 1 on).

A phase is done only when every item in its `validation.md` is checked.
Every `validation.md` includes at least:

- its tests pass locally and in CI
- its demo works as described
- the README is updated if setup or run steps changed

## Schedule

| #  | Phase                        | Branch                        | Target date | Status |
|----|------------------------------|-------------------------------|-------------|--------|
| 1  | Constitution and skeleton    | `phase-01-skeleton`           | 25 Dec 2026 | done   |
| 2  | Database schema              | `phase-02-database`           | 27 Dec 2026 | done   |
| 3  | Authentication               | `phase-03-auth`               | 29 Dec 2026 | done   |
| 4  | Core backend                 | `phase-04-core-backend`       | 31 Dec 2026 | done   |
| 5  | Core frontend                | `phase-05-core-frontend`      | 2 Jan 2027  | done   |
| 6  | Automation (n8n)             | `phase-06-n8n`                | 4 Jan 2027  |        |
| 7  | MCP server                   | `phase-07-mcp`                | 5 Jan 2027  |        |
| 8  | RAG                          | `phase-08-rag`                | 7 Jan 2027  |        |
| 9  | Deployment and CI/CD         | `phase-09-deploy`             | 8 Jan 2027  |        |
| 10 | Final polish                 | `phase-10-polish`             | 9 Jan 2027  |        |

10 January is kept free as a buffer.

---

## Phase 1: Constitution and skeleton

**Status: done.** All items in
[2026-12-23-skeleton/validation.md](2026-12-23-skeleton/validation.md) are
checked.

**Goal:** backend, React and PostgreSQL run locally, and CI runs the tests on
every pull request. No features yet.

- The constitution (`specs/mission.md`, `tech-stack.md`, `roadmap.md`,
  `CLAUDE.md`) is current. The phase's `requirements.md` records any small
  decisions made while building the skeleton.
- `docker-compose.yml` with PostgreSQL (`pgvector/pgvector:pg17`),
  `db/init.sql` for the test database, and the root `.env.example`.
- A FastAPI app with CORS, settings from env, `GET /api/health`, and Alembic
  initialised (no tables yet).
- A Vite + React app with React Router, `services/api.js`, and a placeholder
  page that calls `/api/health`. Vitest is set up.
- `.github/workflows/ci.yml`: on every pull request and push to `main`, run
  pytest (with a PostgreSQL service) and `npm ci && npm test && npm run
  build`.
- `backend/.env.example`, `frontend/.env.example`, and a README with run
  instructions.
- Tests: the health endpoint returns 200; the placeholder page shows "API:
  ok" when the call succeeds and an error when it fails.

**Demo:** run `docker compose up`, the backend and the frontend. The page
shows "API: ok". Open a pull request and watch CI go green.

## Phase 2: Database schema

**Status: done.** All items in
[2026-12-23-database/validation.md](2026-12-23-database/validation.md) are
checked.

**Goal:** all six tables exist, with migrations and seed data.

- SQLAlchemy models and one Alembic migration for `users`, `opponents`,
  `courts`, `matches`, `tags` and `match_tags`, with the keys, unique and
  check constraints and `ON DELETE` rules from `tech-stack.md`.
- `python -m app.seed`: an idempotent seed with a demo user, opponents,
  courts, tags and matches with notes and tags. It refuses to run when
  `APP_ENV=production`. It only needs `hash_password` from `security.py`.
- `conftest.py` with the test database and the guard against using
  `DATABASE_URL`.
- Tests: `alembic upgrade head` and `downgrade base` run cleanly, the
  constraints hold (unique email, unique names per user, the surface check,
  RESTRICT on opponent and court, CASCADE on `match_tags`), and the seed is
  idempotent.

**Demo:** run `alembic upgrade head` and `python -m app.seed`, then show the
tables and the seeded rows in `psql`, including a match with two tags.

## Phase 3: Authentication

**Status: done.** All items in
[2026-12-25-auth/validation.md](2026-12-25-auth/validation.md) are
checked.

**Goal:** a user can register, log in and log out, and protected routes and
pages are closed to everyone else.

- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`,
  bcrypt hashing, JWT and the `get_current_user` dependency.
- `authStore` (token persisted), the auth calls in `api.js`, an `AuthPage`
  with a login/register toggle, a route guard, a nav bar with a logout button
  (logout deletes the token), and a 401 handler that logs out and redirects
  to `/login`.
- Loading and error states on the auth form (wrong password, email taken).
- Tests: register 201/409/422, login 200/401/422, `/me` 200 and 401 for a
  missing, invalid or expired token; frontend tests for the guard, the auth
  form states and logout.

**Demo:** register, land on an empty protected home page, log out, try to
open `/` and get sent to `/login`, then log in again.

## Phase 4: Core backend

**Status: done.** All items in
[2026-12-26-core-backend/validation.md](2026-12-26-core-backend/validation.md)
are checked.

**Goal:** validated and tested CRUD for opponents, courts, tags and matches.

- Routers for `/api/opponents`, `/api/courts`, `/api/tags` and
  `/api/matches`, as in the API table in `tech-stack.md`.
- A services layer (`app/services/`) with the business logic, which phases 7
  (through the API) and 8 build on.
- Matches take `opponent_id`, `court_id` and `tag_ids`, return nested
  opponent, court and tags, and follow the status rule.
- Ownership on every query (404 for another user's row, 422 for another
  user's ids in a body), 409 for duplicate names and for deleting an
  opponent or court that has matches.
- Tests: every endpoint's success path and error codes, including all the
  required cases in `tech-stack.md`.

**Demo:** in Swagger (`/docs`), create an opponent, a court and two tags,
add a planned match, add a score and watch it become played. Show that a
second user gets 404 on the first user's match.

## Phase 5: Core frontend

**Status: done.** All items in
[2026-12-26-core-frontend/validation.md](2026-12-26-core-frontend/validation.md)
are checked.

**Goal:** React pages for all main entities, usable on a phone.

- `opponentStore`, `courtStore`, `tagStore` and `matchStore`, and their calls
  in `api.js`.
- `MatchListPage` (newest first, status badge, opponent, court, surface, tags
  and a two-line notes preview), `MatchFormPage` for add and edit (selects for opponent and court,
  checkboxes for tags, delete with a confirmation step), and
  `OpponentsPage`, `CourtsPage` and `TagsPage` with a list and an inline
  form.
- The match form can add a missing opponent, court or tag in place.
- One look for the whole app: court green and ball yellow, with a bottom tab
  bar on phones.
- Loading, error and empty states on every page, API validation messages
  shown next to the right fields, mobile-first layout from 360px with 44px
  touch targets.
- Tests: Vitest tests for the stores and for the loading, error and empty
  states of the list pages and the match form.

**Demo:** on a phone-width screen, add an opponent, a court and a tag, log a
planned match, edit it to add a score, and delete it.

## Phase 6: Automation (n8n)

**Goal:** a player gets a reminder email the day before a planned match.

- n8n added to `docker-compose.yml`.
- `GET /api/reminders/tomorrow`, protected by the `X-API-Key` header, returns
  tomorrow's planned matches with the player's email.
- An n8n workflow (Schedule Trigger → HTTP Request → Send Email through
  Gmail SMTP) runs once a day. The export is committed as
  `automations/match-reminder.json`, without credentials.
- README section: import the workflow, create the two credentials, run it.
- Tests: the endpoint returns 401 without or with a wrong key, and returns
  only tomorrow's planned matches (not played ones, not other days).

**Demo:** create a planned match for tomorrow, run the workflow manually in
n8n, and receive the reminder email.

## Phase 7: MCP server

**Goal:** an AI assistant can use the journal on the player's behalf.

- `mcp_server/` with the official MCP Python SDK and four tools:
  `list_matches`, `list_opponents`, `list_courts` (read) and `add_match`
  (write). It calls the REST API, logging in with `TJ_EMAIL` and
  `TJ_PASSWORD`.
- CI runs the MCP tests.
- README section: how to connect it to an MCP client (for example Claude
  Desktop or Claude Code).
- Tests: each tool calls the right endpoint with the token, logs in again
  after a 401, and turns API errors into readable tool errors.

**Demo:** in an MCP client, ask "Log a match against Ana tomorrow on the
city clay court" and see it appear in the app.

## Phase 8: RAG

**Goal:** players ask questions about their match notes and see the sources
of each answer.

- pgvector extension and the `note_embeddings` table (migration).
- Notes are embedded with Voyage on create and update. Clearing the notes or
  deleting the match removes the embedding. `python -m app.reindex` fills in
  missing embeddings, including for seed data.
- `POST /api/ask` retrieves the user's top 5 notes and asks Claude to answer
  only from them. It returns the answer and the source matches.
- `AskPage` (`/ask`) with a question box, loading and error states, the
  answer and its source matches as links.
- The phase's `requirements.md` fixes the Voyage model and vector
  dimension.
- Tests (Voyage and Claude replaced by fakes): retrieval never returns
  another user's notes, sources match the retrieved notes, embeddings follow
  create, update, clear and delete, 401 without a token, 422 for a bad
  question, 502 when the provider fails, and a frontend test for the Ask
  page states.

**Demo:** log in as the seeded user and ask "What do I struggle with on
clay?". The answer cites the matching clay matches, and the links open them.

## Phase 9: Deployment and CI/CD

**Goal:** the app runs at a public URL and every merge to `main` deploys it.

- Terraform in `infra/` for the EC2 VM, Elastic IP, security group and key
  pair. Local state and `terraform.tfvars` are git-ignored.
- `backend/Dockerfile`, `frontend/Dockerfile` (build + Caddy),
  `deploy/docker-compose.prod.yml` and `deploy/Caddyfile`, with HTTPS on the
  `sslip.io` address and n8n on its own subdomain.
- `.github/workflows/deploy.yml`: on every push to `main`, run the tests,
  deploy over SSH, then check `/api/health` and fail if it does not answer.
- Production secrets only in GitHub Secrets and n8n credentials. A check that
  no `.env`, `*.tfvars` or `*.tfstate` file is tracked by git.
- n8n and RAG work against the deployed app: the reminder workflow is
  imported into the production n8n, and the AI keys are in the production
  `.env`.
- A check of the app on a real iPhone at the public URL, left over from
  phase 5: the bottom tab bar and the date field.
- README section: `terraform init`, `plan`, `apply`, `destroy`, and which
  GitHub Secrets to set.

**Demo:** merge a small change to `main` and watch the deploy job finish
with a green health check. At the public URL: register, log a match, ask a
question, and run the reminder workflow in the production n8n to receive an
email.

## Phase 10: Final polish

**Goal:** a stranger can understand, run and check the project from the
README alone.

- README: what the app does, the live URL, how to run it locally, how to run
  all tests, how to connect the MCP server, how deployment works, and where
  the n8n workflow lives.
- A fresh clone followed step by step works. Any small bugs found on the way
  are fixed, each with a test.
- Final pass over the deployed app on a phone and on a desktop.

**Demo:** the full flow at the public URL on a phone, then a fresh clone run
locally by following the README.
