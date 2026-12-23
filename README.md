# Tennis Journal

A private journal for recreational tennis players: log matches with
opponents, courts and tags, get reminder emails, and ask questions about
your notes. Built for the IT 502 course.

The project is built in phases (see [specs/roadmap.md](specs/roadmap.md)).
It currently contains the skeleton: PostgreSQL in Docker, a FastAPI backend
with a health check, and a React app that shows whether the API is up.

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
alembic upgrade head
uvicorn app.main:app --reload
```

- Health check: http://localhost:8000/api/health returns `{"status":"ok"}`,
  or 503 if the database is not reachable.
- API docs (Swagger): http://localhost:8000/docs

### 3. Frontend (http://localhost:5173)

In a second terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open http://localhost:5173. The page shows **API: ok** when the backend and
the database are running, and an error message when they are not.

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
`DATABASE_URL`, so they never touch your development data.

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
