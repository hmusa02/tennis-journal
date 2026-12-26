# Tennis Journal

A private journal for recreational tennis players: log matches with
opponents, courts and tags, get reminder emails, and ask questions about
your notes. Built for the IT 502 course.

The project is built in phases (see [specs/roadmap.md](specs/roadmap.md)).
So far it has PostgreSQL in Docker with the six application tables
(migrations and demo seed data), a FastAPI backend with email and password
login and an API for opponents, courts, tags and matches, and a React app
where you log in and keep your matches, opponents, courts and tags. Reminder
emails, the MCP server and questions about your notes come in the next
phases.

## Prerequisites

- Docker (with Docker Compose)
- Python 3.12 or newer
- Node.js 22 LTS or newer

## Run locally

### 1. Database

```bash
cp .env.example .env
docker compose up -d
```

This starts PostgreSQL 17 (with pgvector) and creates two databases:
`tennis_journal` for development and `tennis_journal_test` for the tests.

The database is published on **host port 5433**, not 5432, so it does not
clash with a PostgreSQL already installed on your machine. To use another
port, change `POSTGRES_PORT` in `.env` and the port in `backend/.env`.

`db/init.sql` only runs when the database volume is first created. To start
from scratch, run `docker compose down -v` (this deletes all local data).

### 2. Backend (http://localhost:8000)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head     # create or update the tables
python -m app.seed       # demo data (development only)
uvicorn app.main:app --reload
```

- **`JWT_SECRET`** in `backend/.env` signs the login tokens. It is required
  and needs at least 32 characters. The example value works for local
  development, but the app refuses to start with it when
  `APP_ENV=production`. Generate your own with:

  ```bash
  python -c "import secrets; print(secrets.token_urlsafe(48))"
  ```

  If your `backend/.env` is from an earlier phase, add `JWT_SECRET` to it,
  otherwise the backend, the migrations and the tests do not start. Changing
  the secret logs everyone out.
- `JWT_EXPIRE_MINUTES` is how long a login lasts (default 10080, 7 days).
- `alembic upgrade head` applies all migrations. `alembic downgrade base`
  removes all tables again.
- `python -m app.seed` adds a demo user with opponents, courts, tags and
  eight matches dated around today (six played, two planned, one of them
  tomorrow). Running it again does nothing. It refuses to run when
  `APP_ENV=production`.
- Demo login: **demo@example.com** / **tennis-demo**
- Health check: http://localhost:8000/api/health returns `{"status":"ok"}`,
  or 503 if the database is not reachable.
- API docs (Swagger): http://localhost:8000/docs. To call a protected
  endpoint there, run `POST /api/auth/login`, copy the `access_token` from
  the response, click **Authorize** and paste it.

#### Try the API in Swagger

`/api/opponents`, `/api/courts`, `/api/tags` and `/api/matches` each have
list, create, get, update (`PUT`) and delete. Everyone sees only their own
data. With the demo user authorized, open an endpoint, click **Try it out**,
fill in the body and click **Execute**:

1. `POST /api/opponents` with `{"name": "Ivana"}`, `POST /api/courts` with
   `{"name": "Training Court", "surface": "hard"}`, and `POST /api/tags`
   with `{"name": "evening"}`. Note the `id` in each response.
2. `POST /api/matches` with those ids:

   ```json
   {"opponent_id": 5, "court_id": 5, "match_date": "2027-01-15", "tag_ids": [6]}
   ```

   The match is `planned`, because it has no score.
3. `PUT /api/matches/{match_id}` with the same body plus
   `"score": "6-4 3-6 7-6(5)"`. The match is now `played`. `PUT` replaces the
   whole match, so anything you leave out (score, notes, tags) is cleared.
4. `DELETE /api/opponents/{opponent_id}` returns 409 as long as the opponent
   has a match.

### 3. Frontend (http://localhost:5173)

In a second terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open http://localhost:5173. You are sent to the login page. Log in with the
demo user above, or choose **Register** to create your own account (password:
at least 8 characters, at most 72 bytes). You stay logged in until you log
out or the token expires.

What you can do in the app:

- **Matches** (the home page): all your matches, newest first, with a short
  preview of the notes. Click a match to edit or delete it.
- **Add match**: choose the opponent, court, date and any number of tags.
  "+ New" adds a missing opponent, court or tag without leaving the form. A
  match without a score is planned; with a score, like `6-4 3-6 7-6(5)`, it is
  played.
- **Opponents, Courts, Tags**: add, edit and delete. An opponent or court that
  still has matches cannot be deleted.

The app is made for phones first. To see that layout on a computer, open the
browser's developer tools and choose a phone, or make the window narrow.

## Look at the data

Open `psql` inside the database container (no local PostgreSQL client
needed):

```bash
docker compose exec db psql -U tennis -d tennis_journal
```

Then, at the `tennis_journal=#` prompt:

```sql
\dt                       -- the six tables (plus alembic_version)
\d matches                -- columns, indexes and constraints of one table
SELECT id, email, created_at FROM users;
SELECT * FROM opponents;
SELECT * FROM courts;
SELECT * FROM tags;

-- every match with its opponent, court and tags, newest first
SELECT m.match_date, o.name AS opponent, c.name AS court, c.surface,
       m.score, m.status, string_agg(t.name, ', ' ORDER BY t.name) AS tags
FROM matches m
JOIN opponents o ON o.id = m.opponent_id
JOIN courts c ON c.id = m.court_id
LEFT JOIN match_tags mt ON mt.match_id = m.id
LEFT JOIN tags t ON t.id = mt.tag_id
GROUP BY m.id, o.name, c.name, c.surface
ORDER BY m.match_date DESC;
```

Type `\q` to leave. The full database design is in
[specs/2026-12-23-database/requirements.md](specs/2026-12-23-database/requirements.md).

To start over with an empty database, run `docker compose down -v` (this
deletes all local data), then `docker compose up -d`, `alembic upgrade head`
and `python -m app.seed` again.

## Run the tests

```bash
# Backend: needs the database from step 1 running
cd backend
source .venv/bin/activate
pytest

# Frontend
cd frontend
npm test
```

The backend tests only use `TEST_DATABASE_URL` (the `tennis_journal_test`
database). They refuse to start if it is missing or the same as
`DATABASE_URL`, so they never touch your development data. They run the
migrations on the test database themselves and empty its tables before each
test.

## CI

GitHub Actions (`.github/workflows/ci.yml`) runs on every pull request and
every push to `main`: the backend tests on Python 3.12 against a PostgreSQL
service, and `npm ci`, `npm test` and `npm run build` on Node 22.

## Project docs

- [specs/mission.md](specs/mission.md): what the app is for
- [specs/tech-stack.md](specs/tech-stack.md): stack, data model, API and
  rules
- [specs/roadmap.md](specs/roadmap.md): the ten phases
- `specs/YYYY-MM-DD-<name>/`: requirements, plan and validation for each
  phase
