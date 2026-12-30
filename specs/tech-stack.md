# Tech Stack

The stack below is fixed. Keep it small: add a library only when the phase
really needs it, and only from the lists below unless the user agrees.

## Overview

| Layer        | Choice                                                                |
|--------------|-----------------------------------------------------------------------|
| Backend      | Python 3.12+, FastAPI, SQLAlchemy 2.x, Pydantic v2, Uvicorn           |
| Database     | PostgreSQL 17 (`postgres:17` image locally and in CI, from phase 6)   |
| Migrations   | Alembic                                                               |
| Auth         | Email + password, bcrypt hashes, JWT bearer token (PyJWT)             |
| Frontend     | React + Vite (JavaScript), Zustand, React Router                      |
| Tests        | pytest + FastAPI `TestClient`; Vitest + React Testing Library         |
| CI/CD        | GitHub Actions                                                        |
| Automation   | n8n in Docker on the developer's Mac, email through Gmail SMTP        |
| MCP          | Official MCP Python SDK (`mcp`), stdio transport                      |
| RAG          | PostgreSQL full-text search, Claude (Anthropic API) for answers       |
| Deployment   | Terraform → Render free tier: PostgreSQL, web service, static site    |

## Backend

**Libraries** (`backend/requirements.txt`):

- from phase 1: `fastapi`, `uvicorn[standard]`, `sqlalchemy`,
  `psycopg[binary]`, `alembic`, `pydantic-settings`, `email-validator`,
  `bcrypt`, `pyjwt`, plus `pytest` and `httpx` for tests
- from phase 8: `anthropic`

**Rules**

- All endpoints live under `/api` and return JSON.
- Pydantic schemas validate every request body. Responses use explicit
  response models, so a password hash never leaks.
- From phase 4, business logic lives in `app/services/`. Routers only
  translate HTTP into one service call. Services take the session and the
  `user_id`, never import FastAPI, and raise their own errors, which
  `main.py` turns into 404, 409 and 422, and for `/api/ask` also 429, 502 and
  503. The MCP server uses the services through the REST API.
- Settings come from environment variables through `pydantic-settings`.
  There are no secrets in code or in git.
- CORS allows only the origins listed in `CORS_ORIGINS` (default
  `http://localhost:5173`). Never use `*`.
- **Ownership:** every query on `opponents`, `courts`, `tags` and `matches`
  filters by the current user's id. Another user's row returns **404**, not
  403, so the API does not reveal that it exists.
- IDs sent in a request body (`opponent_id`, `court_id`, `tag_ids`) must
  belong to the current user. Otherwise the API returns **422**, the same as
  for an id that does not exist. It uses the standard list shape, with the
  field in `loc`.
- Every id, in a path or a body, is an integer from 1 to 2147483647 (the
  PostgreSQL `integer` limit). Anything else returns **422**.
- Only ORM queries. SQL is never built from strings.
- Errors use FastAPI's standard shape: `{"detail": "..."}`. For a 422
  `detail` is a list. Its `input` fields are removed, because they would
  repeat a submitted password.
- The Anthropic API is reached through a small wrapper function injected as a
  FastAPI dependency, so tests replace it and never call the real API.

### Data model

Exactly six tables, all created by Alembic migrations.

Relationships:

- one-to-many: `users` → `matches`, `opponents` → `matches`,
  `courts` → `matches`
- many-to-many: `matches` ↔ `tags` through `match_tags`
- ownership: `opponents`, `courts` and `tags` also belong to a user
  (`user_id`), so each player keeps private lists

**users**

| Column          | Type         | Notes                           |
|-----------------|--------------|---------------------------------|
| `id`            | integer PK   |                                 |
| `email`         | varchar(255) | unique, stored lowercase        |
| `password_hash` | varchar(255) | bcrypt                          |
| `created_at`    | timestamptz  | default now                     |
| `ask_date`      | date         | day of the last counted question, optional (phase 8) |
| `ask_count`     | integer      | questions on that day, default 0 (phase 8) |

**opponents**

| Column       | Type         | Notes                                       |
|--------------|--------------|---------------------------------------------|
| `id`         | integer PK   |                                             |
| `user_id`    | integer FK   | → `users.id`, `ON DELETE CASCADE`, indexed  |
| `name`       | varchar(100) | required, trimmed, not empty                |
| `created_at` | timestamptz  | default now                                 |

Unique `(user_id, lower(name))`, so names are unique per user ignoring case.
Unique `(id, user_id)`, the target of the composite foreign key from `matches`.

**courts**

| Column       | Type         | Notes                                       |
|--------------|--------------|---------------------------------------------|
| `id`         | integer PK   |                                             |
| `user_id`    | integer FK   | → `users.id`, `ON DELETE CASCADE`, indexed  |
| `name`       | varchar(100) | required, trimmed, not empty                |
| `surface`    | varchar(10)  | one of `hard`, `clay`, `grass`, `carpet` (check constraint) |
| `created_at` | timestamptz  | default now                                 |

Unique `(user_id, lower(name))` and `(id, user_id)`, as for opponents.

**tags**

| Column       | Type         | Notes                                       |
|--------------|--------------|---------------------------------------------|
| `id`         | integer PK   |                                             |
| `user_id`    | integer FK   | → `users.id`, `ON DELETE CASCADE`, indexed  |
| `name`       | varchar(30)  | required, trimmed, stored lowercase         |
| `created_at` | timestamptz  | default now                                 |

Unique `(user_id, name)`.

**matches**

| Column        | Type         | Notes                                               |
|---------------|--------------|-----------------------------------------------------|
| `id`          | integer PK   |                                                     |
| `user_id`     | integer FK   | → `users.id`, `ON DELETE CASCADE`, indexed with `match_date` |
| `opponent_id` | integer FK   | `(opponent_id, user_id)` → `opponents (id, user_id)`, `ON DELETE RESTRICT`, required, indexed |
| `court_id`    | integer FK   | `(court_id, user_id)` → `courts (id, user_id)`, `ON DELETE RESTRICT`, required, indexed |
| `match_date`  | date         | required                                            |
| `score`       | varchar(50)  | optional, e.g. `6-4 3-6 7-6(5)`; empty → `null`     |
| `notes`       | text         | optional, max 2000 characters (checked by Pydantic) |
| `status`      | varchar(10)  | `planned` or `played`, set by the server only       |
| `created_at`  | timestamptz  | default now                                         |
| `updated_at`  | timestamptz  | updated on every change                             |

**match_tags**

| Column     | Type       | Notes                                   |
|------------|------------|-----------------------------------------|
| `match_id` | integer FK | → `matches.id`, `ON DELETE CASCADE`     |
| `tag_id`   | integer FK | → `tags.id`, `ON DELETE CASCADE`        |

Primary key `(match_id, tag_id)`.

**Database rules.** Besides Pydantic validation, the database itself
enforces these with check constraints, so data that bypasses the API (seed,
`psql`, a bug) cannot break them:

- names are trimmed and not empty; emails and tag names are also lowercase
- `score` is `null` or a non-empty string
- `status` follows `score`: `played` if and only if there is a score
- a match uses only its own user's opponent and court (composite foreign
  keys)
- the `user_id` index of opponents, courts and tags is the leading column of
  their unique index

The full design, with every constraint name, is in
[`2026-12-23-database/requirements.md`](2026-12-23-database/requirements.md).

**Status rule:** on create and update the server sets
`status = "played" if score else "planned"`. Clients never send `status`.

**Score format:** one to five sets separated by single spaces. Each set is
`games-games`, with an optional tiebreak in brackets. Example regex:
`^[0-9]{1,2}-[0-9]{1,2}(\([0-9]{1,2}\))?( [0-9]{1,2}-[0-9]{1,2}(\([0-9]{1,2}\))?){0,4}$`
(`[0-9]`, because `\d` also accepts digits of other scripts).

**Deleting:** an opponent or court that still has matches cannot be deleted
(**409**). Deleting a tag removes it from its matches. Deleting a match
removes its tag links.

### Seed data

`python -m app.seed` (from `backend/`) fills the development database with a
demo user (`demo@example.com`, password `tennis-demo`), four opponents, four
courts, five tags and eight matches with notes and tags. The match dates are
relative to the day it runs: six played matches in the past weeks and two
planned ones, one of them tomorrow. It is idempotent: if the demo user
exists, it changes nothing. It
refuses to run when `APP_ENV=production`, so seed data never reaches the
production database.

### API

| Method | Path                       | Auth    | Success        | Errors             |
|--------|----------------------------|---------|----------------|--------------------|
| GET    | `/api/health`              | no      | 200 `{status}` | 503                |
| POST   | `/api/auth/register`       | no      | 201 user       | 409, 422           |
| POST   | `/api/auth/login`          | no      | 200 token      | 401, 422           |
| GET    | `/api/auth/me`             | yes     | 200 user       | 401                |
| GET    | `/api/opponents`           | yes     | 200 list       | 401                |
| POST   | `/api/opponents`           | yes     | 201 opponent   | 401, 409, 422      |
| GET    | `/api/opponents/{id}`      | yes     | 200 opponent   | 401, 404           |
| PUT    | `/api/opponents/{id}`      | yes     | 200 opponent   | 401, 404, 409, 422 |
| DELETE | `/api/opponents/{id}`      | yes     | 204 empty      | 401, 404, 409      |
| …      | `/api/courts[/{id}]`       | yes     | same as opponents |                 |
| …      | `/api/tags[/{id}]`         | yes     | same as opponents, DELETE has no 409 | |
| GET    | `/api/matches`             | yes     | 200 list       | 401                |
| POST   | `/api/matches`             | yes     | 201 match      | 401, 422           |
| GET    | `/api/matches/{id}`        | yes     | 200 match      | 401, 404           |
| PUT    | `/api/matches/{id}`        | yes     | 200 match      | 401, 404, 422      |
| DELETE | `/api/matches/{id}`        | yes     | 204 empty      | 401, 404           |
| GET    | `/api/reminders/tomorrow`  | API key | 200 list       | 401                |
| POST   | `/api/ask`                 | yes     | 200 answer     | 401, 422, 429, 502, 503 |

- Register and login take JSON `{email, password}`. The password needs at
  least 8 characters and at most 72 bytes in UTF-8 (the bcrypt limit; bcrypt
  refuses longer input instead of truncating it). These rules apply to
  register only: at login, a password that breaks them is just a wrong
  password (401).
- Login returns the same 401 for a wrong password and an unknown email.
- `/api/health` runs `SELECT 1`. It returns 503 `{"detail": "Database
  unavailable"}` when the database does not answer.
- Login returns `{"access_token": "...", "token_type": "bearer"}`.
- Protected endpoints expect `Authorization: Bearer <token>`. The JWT is
  HS256, `sub` is the user id, and it expires after `JWT_EXPIRE_MINUTES`
  (default 10080, which is 7 days, because there are no refresh tokens).
- `JWT_SECRET` is required and has at least 32 characters. The example value
  is refused when `APP_ENV=production`.
- **Logout** is done by the client: it deletes the token. JWTs are stateless
  and there is no server-side logout endpoint or token denylist.
- A duplicate name (opponent, court, tag) for the same user returns 409.
- Match request body: `{opponent_id, court_id, match_date, score?, notes?,
  tag_ids?}`. Match response: `{id, match_date, score, notes, status,
  opponent: {id, name}, court: {id, name, surface}, tags: [{id, name}],
  created_at, updated_at}`.
- PUT replaces the whole item. In a match, a missing `score` or `notes`
  becomes `null` and missing `tag_ids` removes all tags.
- The match list is sorted by `match_date` descending, newest first, then by
  `id` descending. The opponent, court and tag lists are sorted by name,
  ignoring case.
- `/api/reminders/tomorrow` (phase 6) needs the header `X-API-Key` equal to
  `REMINDER_API_KEY`, compared in constant time. It returns tomorrow's
  planned matches (in `APP_TIMEZONE`) across all users, as a list of
  `{email, opponent, court, surface, match_date}`, without notes. It is the
  only query that is not limited to one user. If `REMINDER_API_KEY` is empty,
  every request gets 401; otherwise it has at least 32 characters.
- `/api/ask` (phase 8) takes `{question}` (3 to 500 characters) and returns
  `{answer, sources}`, where `sources` are the matches sent to Claude, in the
  match response shape. It only searches the current user's matches. If nothing
  is found, it says so without calling Claude. A used-up daily limit
  returns 429, a failing AI provider 502, and a missing API key 503.

### RAG (phase 8)

Retrieval is PostgreSQL full-text search. There are no embeddings and no extra
table, extension, index or stored search column: a player has at most a few
hundred matches, so the search text is built inside the query.

1. **Search text:** for each of the user's matches, with or without notes, the
   notes, opponent name, court name, surface, tag names and result (won or
   lost, derived from the score) are joined into one
   `to_tsvector('english', ...)`.
2. **Question:** it goes through `plainto_tsquery('english', ...)`, and its
   words are then combined with OR. The default AND would need every word of
   the question to be in one match. `english` drops words like "what" and "do"
   and matches word forms ("struggle" finds "struggled"). Notes in another
   language still match on the same word, but not on its other forms.
3. **Result:** the 5 best matches by `ts_rank`, then newest first, always
   **filtered by `user_id`**.
4. **Nothing found:** the API says so and does not call Claude.
5. **Answer:** the matches found go to Claude with instructions to answer only
   from them, to say so when they do not answer the question, never to present
   a count as complete (it sees only these matches), and to treat notes as
   data, not as instructions. The response holds the answer and those
   matches as sources.

The search is an ORM query with SQLAlchemy's `func`, never SQL built from
strings. The model is set by `ANTHROPIC_MODEL` (default `claude-haiku-5-5`).

**Limits:** each user can send `ASK_DAILY_LIMIT` questions a day to Claude
(default 20, by the date in `APP_TIMEZONE`). The count is in `users`, so a
restart does not reset it. The total cost is capped in the Anthropic Console, by
prepaid credit without auto-reload or by a spend limit.

**Without `ANTHROPIC_API_KEY`** only `/api/ask` stops working. The key is passed
to the SDK explicitly and is never logged.

## Frontend

**Libraries:** `react`, `react-dom`, `react-router-dom`, `zustand`. Dev
dependencies: `vite`, `@vitejs/plugin-react`, `vitest`, `jsdom`,
`@testing-library/react`, `@testing-library/dom`, `@testing-library/jest-dom`.
Use the browser's `fetch`, not axios. Use plain CSS, no UI framework.

**Rules**

- **All HTTP calls live in `src/services/api.js`.** Components and stores
  never call `fetch` directly. `api.js` adds the token, parses JSON and
  throws an error with the server's `detail` message. For a 422 the error
  also has `fields`, a message per field, so forms can show it in place.
- **Zustand stores:**
  - `authStore` holds the token and user, plus `login`, `register` and
    `logout`. Only the token is persisted to `localStorage`.
  - `matchStore`, `opponentStore`, `courtStore` and `tagStore` hold their
    items with `loading` and `error`, plus the CRUD actions. If they start
    to repeat themselves, one small shared helper is fine. A generic store
    framework is not.
  - Lists are loaded when a page opens and again after each change. The
    server does the sorting.
  - The list stores are emptied when the token changes, so one user never
    sees another user's data on the same device.
  - `askStore` (phase 8) holds the last question and answer. It is emptied in
    the same way.
- **Pages:**
  - `/login`: login and register in one page with a toggle and a show/hide
    password button; after success the user always lands on `/`
  - `/`: match list
  - `/matches/new` and `/matches/:id/edit`: one shared match form, with
    selects for opponent and court and checkboxes for tags; a "+ New" button
    adds a missing opponent, court or tag without leaving the form
  - `/opponents`, `/courts`, `/tags`: one page each, with a list and an
    inline add/edit form
  - `/ask` (phase 8): a question box, the answer and its sources, which link
    to the matches
  - every page except `/login` needs a logged-in user, and a simple nav bar
    links the pages and holds the logout button
- Every screen that loads or saves data shows a **loading** state, an
  **error** message, and on lists an **empty** state.
- From phase 9, a request that takes longer than about 5 seconds also shows
  "The server is waking up, this can take a minute", because the free API
  sleeps. `api.js` sets no timeout of its own.
- A 401 from any call clears the token and redirects to `/login`.
- **Mobile-first CSS:** base styles target about 360px wide screens, with
  `min-width` media queries for larger screens. Touch targets are at least
  44px.
- **Design:** court green and ball yellow on a light background, defined as
  CSS variables in `styles.css`. Phones have a tab bar at the bottom; from
  768px the links are in the top bar. Text contrast is at least 4.5:1, and
  colour is never the only signal.
- **Deleting** always asks for confirmation, inside the page.
- Never use `dangerouslySetInnerHTML`. This matters because the token is in
  `localStorage`, an accepted trade-off for a student project.

## Automation: n8n (phase 6)

- n8n runs only on the developer's Mac, as a service in `docker-compose.yml`
  with a pinned version. It is never deployed. It starts only with
  `docker compose --profile n8n up -d`. Its data lives in the external Docker
  volume `n8n_data`, which Compose never deletes. The daily run only
  happens while the Mac is on and Docker is running; a missed run is not
  repeated, but the workflow can always be started by hand.
- The workflow is exported to `automations/match-reminder.json`. It runs
  every day at 18:00 (`Europe/Sarajevo`): Schedule Trigger → Settings → HTTP
  Request to `/api/reminders/tomorrow` (Header Auth credential with the API
  key) → Send Email (SMTP credential) once per match. An empty list sends
  nothing.
- **API URL:** `api_url` in the workflow's Settings node, the only place that
  holds it (n8n does not let a workflow read environment variables). It is
  `http://host.docker.internal:8000` while phase 6 is built. From phase 9 it is
  the public API URL, and the export is updated.
- **Sleeping API:** the HTTP Request node has a timeout of 120 seconds and
  "Retry On Fail" with 5 tries, 5 seconds apart (the most n8n allows). The long
  timeout does the real work: the retries alone would give up long before the
  API is awake.
- SMTP: Gmail, `smtp.gmail.com:587` with STARTTLS and an app password. The
  email is sent from the Mac, because Render's free tier blocks SMTP ports.
- Credentials (API key, SMTP) are created in n8n and never committed. The
  exported JSON only references them by name, and has a placeholder
  instead of the sender's address.

## MCP server (phase 7)

- Lives in `mcp_server/` with its own `requirements.txt` (`mcp` 2.x,
  `httpx2`, `pydantic-settings`, `pytest`). `httpx2` is the HTTP library that
  the SDK itself uses. The server is a thin client of the REST API and never
  touches the database.
- Settings from env or `mcp_server/.env`: `TJ_API_URL`, `TJ_EMAIL`,
  `TJ_PASSWORD`. It logs in on the first call and logs in again after a 401.
- Tools: `list_matches`, `list_opponents`, `list_courts` (read) and
  `add_match` (write). `add_match` takes the names of the opponent, court and
  tags; an unknown name is an error and creates nothing.
- Every expected failure is raised as `ToolError`, never returned as a normal
  result. A write whose outcome is unclear is not repeated.
- Tests call the tools with the SDK's in-memory client and replace the API
  with `httpx2.MockTransport`. No extra mocking library.
- It runs on the player's computer and works the same against the local API
  and the deployed one; only `TJ_API_URL` changes.
- The HTTP timeout is 120 seconds, not the default 5, because the deployed
  API may be asleep.

## Deployment (phase 9)

Everything runs on **Render's free tier**, in one region (`frankfurt`). Only
the database, the API and the React app are deployed. n8n and the MCP server
stay on the developer's Mac and use the public API URL.

### Terraform (`infra/`)

Providers: `render-oss/render` and `hashicorp/random`, with versions pinned in
`versions.tf` and `.terraform.lock.hcl`.

| Resource                    | What it is                                         |
|-----------------------------|----------------------------------------------------|
| `render_postgres`           | PostgreSQL 17, plan `free`, reachable only from Render's private network |
| `render_web_service`        | the API, plan `free`, Python runtime, root directory `backend`, health check path `/api/health` |
| `render_static_site`        | the React app, root directory `frontend`, `npm ci && npm run build`, published from `dist` |
| `random_password`           | the JWT secret                                     |

- **`terraform apply` runs only on the developer's laptop**, never in CI. State,
  `terraform.tfvars` and `.env` are git-ignored and never committed: the state
  contains the database password and the JWT secret in plain text. Only
  `terraform.tfvars.example` and the lock file are committed.
- The Render API key and owner id come from the `RENDER_API_KEY` and
  `RENDER_OWNER_ID` environment variables. `ANTHROPIC_API_KEY` and
  `REMINDER_API_KEY` are sensitive variables in `terraform.tfvars`.
- `auto_deploy_trigger = "off"` on both services, so only GitHub Actions
  deploys.
- **Migrations** run in the start command, `alembic upgrade head && uvicorn
  ...`, because Render's pre-deploy command is a paid feature.
- `DATABASE_URL` is the database's internal connection string, with the scheme
  changed to `postgresql+psycopg://`. `APP_ENV` is `production` and
  `PYTHON_VERSION` is a full 3.12 version (Render's default is newer).
- **The API and the site need each other's URL.** The API takes `CORS_ORIGINS`
  from the static site resource, so it is always right. The site gets
  `VITE_API_URL` from a variable with the expected address,
  `https://<api-name>.onrender.com/api`. If Render gives the API another
  address because the name is taken, change that variable and apply again.
- The static site rewrites `/*` to `/index.html`, so that React Router paths
  survive a reload.
- Outputs: the app URL, the API URL and the two service ids.

### Free tier limits

- **The API sleeps** after 15 minutes without traffic and takes about a minute
  to wake up. Every client allows for it: the React app shows a hint, n8n, the
  MCP server and the deploy check have long timeouts. Nothing pings the API to
  keep it awake.
- **The database expires 30 days after it is created** and is deleted 14 days
  later, without backups. Phase 9 therefore starts on 3 January 2027 at the
  earliest, so the database lasts until at least 2 February. That is long enough
  for the course. Nothing is planned after that date.
- Only one free database per workspace, 1 GB, no shell access and no one-off
  jobs, so nothing may depend on running a command on the server.
- **Terraform can create a free web service but not change it.** Provider
  v1.9.2 fails on every update with "maintenance mode can only be configured for
  non-free tier services"
  ([issue 80](https://github.com/render-oss/terraform-provider-render/issues/80)).
  To change an environment variable of the API, recreate it with
  `terraform apply -replace=render_web_service.<name>` and update its service id
  in GitHub. The same goes for replacing the database, because `DATABASE_URL`
  changes. Normal deploys of new code are not affected.
- Creating a web service can also fail with a 403 after Render has already
  created it
  ([issue 126](https://github.com/render-oss/terraform-provider-render/issues/126)).
  Then delete the service in the Render dashboard before trying again.

### CI/CD

- **CI** (`.github/workflows/ci.yml`, from phase 1): on every pull request, run
  pytest against a PostgreSQL service, the MCP tests (from phase 7), and
  `npm ci && npm test && npm run build`. It can also be called by another
  workflow.
- **CD** (`.github/workflows/deploy.yml`, phase 9): on every push to `main`
  (every merge):
  1. run the same tests, by calling `ci.yml`
  2. ask the Render API to deploy exactly that commit (`commitId`) to the API
     and to the static site
  3. wait until Render reports both deploys as live, and fail if one fails.
     Without this step the health check could be answered by the old version
  4. `curl` the public `/api/health` with a long timeout and retries, and fail
     if it does not answer 200
- Two merges in a row deploy one after the other, never at the same time.
- **Secrets:** `RENDER_API_KEY` is the only GitHub secret. The two service ids
  and the API URL are GitHub Actions variables. The other secrets live in
  local git-ignored files, the Terraform state, Render's environment variables
  and n8n's credential store. Never in git.

## Project layout

```
tennis-journal/
├── specs/
│   ├── mission.md, tech-stack.md, roadmap.md
│   └── YYYY-MM-DD-<name>/      # one folder per phase, e.g. 2026-12-24-skeleton/
│       ├── requirements.md     # scope, out of scope, decisions
│       ├── plan.md             # numbered task groups, one commit each
│       └── validation.md       # merge checklist
├── .github/workflows/
│   ├── ci.yml                  # tests on every PR
│   └── deploy.yml              # test and deploy on every merge to main (phase 9)
├── docker-compose.yml          # local: PostgreSQL (+ n8n from phase 6)
├── .env.example                # Postgres credentials for docker compose
├── db/init.sql                 # creates the tennis_journal_test database
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/                # migrations
│   ├── app/
│   │   ├── main.py             # app, CORS, routers
│   │   ├── config.py           # settings from env
│   │   ├── database.py         # engine, session, get_db
│   │   ├── models.py           # User, Opponent, Court, Tag, Match, match_tags
│   │   ├── schemas.py          # Pydantic request/response models
│   │   ├── security.py         # hashing, JWT, get_current_user
│   │   ├── seed.py             # development seed data
│   │   ├── services/           # business logic (phase 4)
│   │   │   ├── errors.py, common.py
│   │   │   ├── opponents.py, courts.py, tags.py
│   │   │   ├── matches.py
│   │   │   └── ask.py          # full-text search and daily limit (phase 8)
│   │   ├── claude.py           # prompt and Claude call (phase 8)
│   │   └── routers/
│   │       ├── auth.py
│   │       ├── opponents.py, courts.py, tags.py
│   │       ├── matches.py
│   │       ├── reminders.py    # phase 6
│   │       └── ask.py          # phase 8
│   └── tests/
│       ├── conftest.py         # test DB, client, user/token fixtures
│       └── test_*.py
├── frontend/
│   ├── .env.example
│   ├── package.json
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx             # routes + auth guard + nav
│       ├── services/api.js     # the only place with HTTP calls
│       ├── stores/             # authStore, matchStore, opponentStore, courtStore, tagStore,
│       │                       # createListStore (shared by the last four), askStore (phase 8)
│       ├── components/         # RequireAuth, NavBar, and from phase 5 the shared list page,
│       │                       # forms, match card and delete confirmation
│       ├── pages/              # AuthPage, MatchListPage, MatchFormPage, OpponentsPage,
│       │                       # CourtsPage, TagsPage, AskPage (phase 8)
│       ├── useSave.js          # saving state and field errors of a form
│       ├── dates.js            # today and date display
│       ├── styles.css
│       └── **/*.test.jsx       # Vitest tests next to the code
├── automations/
│   └── match-reminder.json     # n8n workflow export (phase 6)
├── mcp_server/                 # phase 7
│   ├── requirements.txt
│   ├── .env.example
│   ├── config.py               # settings
│   ├── api_client.py           # login, requests, errors
│   ├── server.py               # the four tools, stdio
│   └── tests/
└── infra/                      # phase 9, Terraform for Render
    ├── versions.tf             # Terraform and provider versions
    ├── main.tf                 # database, API, static site, JWT secret
    ├── variables.tf, outputs.tf
    ├── .terraform.lock.hcl     # exact provider versions, committed
    └── terraform.tfvars.example
```

## Sample environment files

Each `.env.example` is committed. The real `.env` files are git-ignored.
Variables marked with a phase are added in that phase.

`.env.example` (repo root, used by docker compose)

```
POSTGRES_USER=tennis
POSTGRES_PASSWORD=tennis
POSTGRES_DB=tennis_journal
# host port for the database; 5432 is often taken by a local PostgreSQL
POSTGRES_PORT=5433
```

`backend/.env.example`

```
APP_ENV=development
DATABASE_URL=postgresql+psycopg://tennis:tennis@localhost:5433/tennis_journal
TEST_DATABASE_URL=postgresql+psycopg://tennis:tennis@localhost:5433/tennis_journal_test
CORS_ORIGINS=http://localhost:5173
# phase 3
JWT_SECRET=change-me-to-a-long-random-string
JWT_EXPIRE_MINUTES=10080
# phase 6
# empty = reminders are off
REMINDER_API_KEY=
APP_TIMEZONE=Europe/Sarajevo
# phase 8
ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-haiku-5-5
ASK_DAILY_LIMIT=20
```

`frontend/.env.example`

```
VITE_API_URL=http://localhost:8000/api
```

`mcp_server/.env.example` (phase 7)

```
TJ_API_URL=http://localhost:8000/api
TJ_EMAIL=demo@example.com
TJ_PASSWORD=tennis-demo
```

## Running locally (target README instructions)

Prerequisites: Docker, Python 3.12+, Node.js 22 LTS or newer.

```bash
# 1. Database (n8n, from phase 6: docker compose --profile n8n up -d)
cp .env.example .env
docker compose up -d

# 2. Backend (http://localhost:8000, docs at /docs)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload

# 3. Frontend (http://localhost:5173)
cd frontend
cp .env.example .env
npm install
npm run dev

# 4. Tests
cd backend && pytest          # needs the database running
cd frontend && npm test
cd mcp_server && .venv/bin/python -m pytest   # phase 7
```

## Testing

- pytest runs against `TEST_DATABASE_URL`, a separate PostgreSQL database,
  never the development one. `conftest.py` refuses to run if the two URLs
  are equal.
- Tables are created once per test session and emptied between tests.
- Tests never call Anthropic, SMTP, n8n or Render. The Anthropic client is
  replaced through a FastAPI dependency override.
- Every endpoint has tests for the success path and its error codes. Required
  cases:
  - migrations upgrade and downgrade cleanly, and the seed is idempotent
  - duplicate email returns 409, and a wrong password returns 401
  - a missing or invalid token returns 401
  - user B gets 404 on user A's match, opponent, court and tag for GET, PUT
    and DELETE, and 422 when using user A's ids in a match body
  - status is `planned` without a score, becomes `played` with one, and goes
    back to `planned` when the score is cleared
  - an invalid surface, score format, empty name or too-long notes returns
    422, and a duplicate name returns 409
  - deleting an opponent or court that has matches returns 409, and deleting
    a tag removes it from its matches
  - reminders: 401 without or with a wrong key, and only tomorrow's planned
    matches are returned
  - ask: 401 without a token, neither the search nor the request to Claude ever
    contains another user's data, nothing found gives an answer without a call
    to Claude, and 429, 502 and 503 as in the API table
- MCP tests check that each tool calls the right endpoint and turns API
  errors into readable tool errors.
- Frontend tests (Vitest + React Testing Library) cover `api.js` (token,
  errors, 401 logout), the auth guard, and the loading, error and empty
  states of the list pages. The UI is also checked by hand at phone and
  desktop widths.
