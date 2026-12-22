# Tech Stack

The stack below is fixed. Keep it small: add a library only when the phase
really needs it.

## Overview

| Layer      | Choice                                                         |
|------------|----------------------------------------------------------------|
| Backend    | Python 3.12+, FastAPI, SQLAlchemy 2.x, Pydantic v2, Uvicorn    |
| Database   | PostgreSQL 17 (Docker Compose for local development)           |
| Migrations | Alembic                                                        |
| Auth       | Email + password, bcrypt hashes, JWT bearer token (PyJWT)      |
| Frontend   | React + Vite (JavaScript), Zustand, React Router               |
| Tests      | pytest + FastAPI `TestClient` against a separate test database |

## Backend

**Libraries** (`backend/requirements.txt`): `fastapi`, `uvicorn[standard]`,
`sqlalchemy`, `psycopg[binary]`, `alembic`, `pydantic-settings`,
`email-validator`, `bcrypt`, `pyjwt`, plus `pytest` and `httpx` for tests.

**Rules**

- All endpoints live under `/api` and return JSON.
- Pydantic schemas validate every request body. Responses use explicit
  response models, so a password hash never leaks.
- Settings come from environment variables through `pydantic-settings`.
  There are no secrets in code.
- CORS allows only the origins listed in `CORS_ORIGINS` (default
  `http://localhost:5173`). Never use `*`.
- Every match query filters by the current user's id. Another user's match
  returns **404**, not 403, so the API does not reveal that it exists.
- Only ORM queries. SQL is never built from strings.
- Errors use FastAPI's standard shape: `{"detail": "..."}`.

### Data model

Exactly two tables.

**users**

| Column          | Type         | Notes                           |
|-----------------|--------------|---------------------------------|
| `id`            | integer PK   |                                 |
| `email`         | varchar(255) | unique, stored lowercase        |
| `password_hash` | varchar(255) | bcrypt                          |
| `created_at`    | timestamptz  | default now                     |

**matches**

| Column       | Type         | Notes                                              |
|--------------|--------------|----------------------------------------------------|
| `id`         | integer PK   |                                                    |
| `user_id`    | integer FK   | → `users.id`, `ON DELETE CASCADE`, indexed         |
| `opponent`   | varchar(100) | required, trimmed, not empty                       |
| `match_date` | date         | required                                           |
| `surface`    | varchar(10)  | one of `hard`, `clay`, `grass`, `carpet`           |
| `score`      | varchar(50)  | optional, e.g. `6-4 3-6 7-6(5)`; empty → `null`    |
| `notes`      | text         | optional, max 2000 characters (checked by Pydantic) |
| `status`     | varchar(10)  | `planned` or `played`, set by the server only      |
| `created_at` | timestamptz  | default now                                        |
| `updated_at` | timestamptz  | updated on every change                            |

**Status rule:** on create and update the server sets
`status = "played" if score else "planned"`. Clients never send `status`.

**Score format:** one to five sets separated by single spaces. Each set is
`games-games`, with an optional tiebreak in brackets. Example regex:
`^\d{1,2}-\d{1,2}(\(\d{1,2}\))?( \d{1,2}-\d{1,2}(\(\d{1,2}\))?){0,4}$`.

### API

| Method | Path                 | Auth | Success          | Errors        |
|--------|----------------------|------|------------------|---------------|
| GET    | `/api/health`        | no   | 200 `{status}`   |               |
| POST   | `/api/auth/register` | no   | 201 user         | 409, 422      |
| POST   | `/api/auth/login`    | no   | 200 token        | 401, 422      |
| GET    | `/api/auth/me`       | yes  | 200 user         | 401           |
| GET    | `/api/matches`       | yes  | 200 list         | 401           |
| POST   | `/api/matches`       | yes  | 201 match        | 401, 422      |
| GET    | `/api/matches/{id}`  | yes  | 200 match        | 401, 404      |
| PUT    | `/api/matches/{id}`  | yes  | 200 match        | 401, 404, 422 |
| DELETE | `/api/matches/{id}`  | yes  | 204 empty        | 401, 404      |

- Register and login take JSON `{email, password}`. The password needs 8 to
  72 characters (the bcrypt limit).
- Login returns `{"access_token": "...", "token_type": "bearer"}`.
- Protected endpoints expect `Authorization: Bearer <token>`. The JWT is
  HS256, `sub` is the user id, and it expires after `JWT_EXPIRE_MINUTES`
  (default 60). No refresh tokens.
- The match list is sorted by `match_date` descending, newest first.

## Frontend

**Libraries:** `react`, `react-dom`, `react-router-dom`, `zustand`. Use the
browser's `fetch`, not axios. Use plain CSS, no UI framework.

**Rules**

- **All HTTP calls live in `src/services/api.js`.** Components and stores
  never call `fetch` directly. `api.js` adds the token, parses JSON and
  throws an error with the server's `detail` message.
- **Zustand stores:**
  - `authStore` holds the token and user, plus `login`, `register` and
    `logout`. Only the token is persisted to `localStorage`.
  - `matchStore` holds the matches with `loading` and `error`, plus the CRUD
    actions.
- **Three screens:** `/login` (login and register in one page with a toggle),
  `/` (match list), and `/matches/new` and `/matches/:id/edit` (one shared
  form).
- Every screen that loads or saves data shows a **loading** state, an
  **error** message, and on the list an **empty** state.
- A 401 from any call clears the token and redirects to `/login`.
- **Mobile-first CSS:** base styles target about 360px wide screens, with
  `min-width` media queries for larger screens. Touch targets are at least
  44px.
- Never use `dangerouslySetInnerHTML`. This matters because the token is in
  `localStorage`, an accepted trade-off for a student project.

## Project layout

```
tennis-journal/
├── specs/                      # mission, tech-stack, roadmap
├── docker-compose.yml          # PostgreSQL only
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
│   │   ├── models.py           # User, Match
│   │   ├── schemas.py          # Pydantic request/response models
│   │   ├── security.py         # hashing, JWT, get_current_user
│   │   └── routers/
│   │       ├── auth.py
│   │       └── matches.py
│   └── tests/
│       ├── conftest.py         # test DB, client, user/token fixtures
│       ├── test_auth.py
│       └── test_matches.py
└── frontend/
    ├── .env.example
    ├── package.json
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx             # routes + auth guard
        ├── services/api.js     # the only place with HTTP calls
        ├── stores/authStore.js
        ├── stores/matchStore.js
        ├── pages/AuthPage.jsx
        ├── pages/MatchListPage.jsx
        ├── pages/MatchFormPage.jsx
        └── styles.css
```

## Sample environment files

Each `.env.example` is committed. The real `.env` files are git-ignored.

`.env.example` (repo root, used by docker compose)

```
POSTGRES_USER=tennis
POSTGRES_PASSWORD=tennis
POSTGRES_DB=tennis_journal
```

`backend/.env.example`

```
DATABASE_URL=postgresql+psycopg://tennis:tennis@localhost:5432/tennis_journal
TEST_DATABASE_URL=postgresql+psycopg://tennis:tennis@localhost:5432/tennis_journal_test
JWT_SECRET=change-me-to-a-long-random-string
JWT_EXPIRE_MINUTES=60
CORS_ORIGINS=http://localhost:5173
```

`frontend/.env.example`

```
VITE_API_URL=http://localhost:8000/api
```

## Running locally (target README instructions)

Prerequisites: Docker, Python 3.12+, Node.js 22 LTS or newer.

```bash
# 1. Database
cp .env.example .env
docker compose up -d

# 2. Backend (http://localhost:8000, docs at /docs)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload

# 3. Frontend (http://localhost:5173)
cd frontend
cp .env.example .env
npm install
npm run dev

# 4. Tests (from backend/, with the database running)
pytest
```

## Testing

- pytest runs against `TEST_DATABASE_URL`, a separate PostgreSQL database,
  never the development one. `conftest.py` refuses to run if the two URLs
  are equal.
- Tables are created once per test session and emptied between tests.
- Every endpoint has tests for the success path and its error codes. Required
  cases:
  - duplicate email returns 409, and a wrong password returns 401
  - a missing or invalid token returns 401
  - user B gets 404 on user A's match for GET, PUT and DELETE
  - status is `planned` without a score, becomes `played` with one, and goes
    back to `planned` when the score is cleared
  - an invalid surface, score format or empty opponent returns 422
- The frontend is checked by hand in the browser at phone and desktop widths.

## Later phases (proposed, confirmed when the phase starts)

| Feature         | Proposed approach                                                          |
|-----------------|----------------------------------------------------------------------------|
| Reminders       | n8n (self-hosted, added to docker compose) calls a backend endpoint protected by an API key |
| RAG over notes  | pgvector in the same PostgreSQL, with a helper table for note embeddings; the LLM and embedding provider are chosen in that phase; retrieval always filters by user |
| MCP tool        | Official MCP Python SDK; a thin server that calls the REST API with the user's JWT |
| Deploy          | Terraform; the cloud provider is chosen in that phase                      |
