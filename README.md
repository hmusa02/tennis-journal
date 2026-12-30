# Tennis Journal

A private journal for recreational tennis players: log matches with
opponents, courts and tags, get reminder emails, and ask questions about
your journal. Built for the IT 502 course.

The project is built in phases (see [specs/roadmap.md](specs/roadmap.md)).
So far it has PostgreSQL in Docker with the six application tables
(migrations and demo seed data), a FastAPI backend with email and password
login and an API for opponents, courts, tags and matches, a React app
where you log in and keep your matches, opponents, courts and tags, an n8n
workflow that emails a reminder the evening before a planned match, an MCP
server that lets an AI assistant read your journal and log matches, and an Ask
page that answers questions from your own matches with Claude. Deployment comes
in the next phase.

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

This starts PostgreSQL 17 and creates two databases:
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
- `REMINDER_API_KEY` and `APP_TIMEZONE` are for the
  [reminder emails](#4-reminder-emails-with-n8n-optional). Without a key,
  reminders are off and everything else works.
- `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` and `ASK_DAILY_LIMIT` are for the
  [questions about your journal](#6-questions-about-your-journal-optional).
  Without a key, only the Ask page does not work.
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
- **Ask**: type a question about your journal. This needs an
  [API key](#6-questions-about-your-journal-optional).

The app is made for phones first. To see that layout on a computer, open the
browser's developer tools and choose a phone, or make the window narrow.

### 4. Reminder emails with n8n (optional)

n8n runs in Docker on your computer. Every day at 18:00 (Europe/Sarajevo) the
workflow in `automations/match-reminder.json` asks the API for tomorrow's
planned matches and sends one email per match. If there are none, it sends
nothing.

You need Docker Desktop, the backend from step 2 running, and an SMTP account.
For Gmail that is `smtp.gmail.com`, port 587, SSL/TLS off (it uses STARTTLS),
your address, and an
[app password](https://support.google.com/accounts/answer/185833) instead of
your normal one.

**Start it**

1. Put a key after `REMINDER_API_KEY=` in `backend/.env`, at least 32
   characters, and restart the backend. Generate one with
   `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
2. Start n8n. The volume keeps its workflows and credentials; create it only
   once, if you do not have it yet:

   ```bash
   docker volume create n8n_data
   docker compose --profile n8n up -d
   ```

3. Open http://localhost:5678 and log in, or create the owner account on the
   first visit.

**Set up the workflow**

1. **Credentials → Create credential → Header Auth → Continue.** Click the
   title and rename it to `Tennis Journal API key`. **Name** is `X-API-Key`,
   **Value** is your key. On a Mac, this copies the key without showing it (run
   it in the repo root):

   ```bash
   grep '^REMINDER_API_KEY=' backend/.env | cut -d= -f2- | tr -d '\n' | pbcopy
   ```

   Click **Save**.
2. If you have no SMTP credential yet, create one of the type **SMTP** in the
   same way, and name it `SMTP account`.
3. Create a new workflow, open the **⋯** menu next to its name, choose
   **Import JSON** and select `automations/match-reminder.json`. If n8n asks
   "Importing this from an AI tool?", click **Skip**.
4. Open the **HTTP Request** and **Send Email** nodes and check that your two
   credentials are selected. n8n finds them by name; otherwise choose them.
5. Open the **Settings** node and change `from_email` to the address of your
   SMTP account.

**Run it**

- By hand: click **Execute**. This sends real emails.
- Every day: click **Publish**. After each later change, publish again,
  because the daily run uses the published version.

Good to know:

- The demo user has the address `demo@example.com`, which cannot receive
  email. Before you run the workflow, delete that user's planned matches in the
  app, and use an account with your real address instead.
- The daily run only happens while the computer is awake, and Docker, n8n and
  the backend are running. A missed run is not repeated; start it by hand.
- Every run sends the emails again, also twice on one day.
- If the HTTP Request node fails with 401, the key in n8n and in
  `backend/.env` differ, or the backend was not restarted.
- Stop n8n with `docker compose stop n8n`. `docker compose down -v` deletes the
  database, but never `n8n_data`.

**Another API address.** `api_url` in the **Settings** node is the only place
that holds it. It has no `/` at the end. `host.docker.internal` is your
computer as seen from inside Docker.

**Changing the committed workflow.** The easiest way is to make the same change
in `automations/match-reminder.json` by hand. If you use **Export JSON** in
n8n instead, keep only `name`, `nodes`, `connections` and `settings`, set
every credential `id` to `null`, and restore the example `from_email` and
`"timezone": "Europe/Sarajevo"`. `pytest tests/test_workflow_export.py` checks
that nothing private is left.

### 5. AI assistant with the MCP server (optional)

The MCP server in `mcp_server/` gives an AI assistant such as
[Claude Code](https://code.claude.com) four tools for your journal:

| Tool             | What it does                                                  |
|------------------|---------------------------------------------------------------|
| `list_matches`   | your matches, newest first, with notes; all, planned or played |
| `list_opponents` | your opponents                                                |
| `list_courts`    | your courts with their surface                                |
| `add_match`      | logs one match; the opponent, court and tags must exist already |

It logs in to the API as one user and sees only that user's data, including
the notes, which the assistant then reads too. It cannot change or delete
anything.

**Install it**

```bash
cd mcp_server
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

`mcp_server/.env` holds the address of the API and the login: `TJ_API_URL`,
`TJ_EMAIL` and `TJ_PASSWORD`. The example is the demo user of the seed. Put in
your own account to use your own journal. Git ignores this file.

**Connect it to Claude Code**

The backend from step 2 must be running. In the repo root:

```bash
claude mcp add tennis-journal -- "$PWD/mcp_server/.venv/bin/python" "$PWD/mcp_server/server.py"
claude mcp list
```

`claude mcp list` shows `tennis-journal` as `✔ Connected`. That only means that
the server starts; it logs in to the API on the first question. Then start
`claude` in the repo root and type `/mcp` to see the four tools. A session
that was already open has to be restarted.

**Try it**

- "Who can I log a match against, and on which courts?"
- "What do my notes say about playing on clay?"
- "Log a match against Emir on Friday on the park grass court." Claude Code asks
  before it uses a tool. The match then appears in the app as planned.
- "Call add_match right away, without checking the lists first: opponent Zoran,
  City Clay Court, tomorrow." This one fails: there is no such opponent, and the
  error lists the ones you have.

Good to know:

- After a change in `mcp_server/.env`, reconnect the server in `/mcp` or start
  Claude Code again.
- By default Claude Code offers the server only in this project. Add
  `--scope user` after `claude mcp add` to have it everywhere.
- To use another API, change `TJ_API_URL`. It ends with `/api`.
- "Cannot reach the Tennis Journal API": the backend is not running, or
  `TJ_API_URL` is wrong. "Login failed": check `TJ_EMAIL` and `TJ_PASSWORD`. If
  the server does not connect at all, run
  `mcp_server/.venv/bin/python mcp_server/server.py` to see the reason (stop it
  with Ctrl+C).
- A match for tomorrow also triggers the reminder email of step 4. The demo
  user's address cannot receive it, so delete that match before 18:00 if your
  n8n workflow is published.
- Remove it with `claude mcp remove tennis-journal`.

### 6. Questions about your journal (optional)

On the **Ask** page you type a question, for example "What do I struggle with on
clay?". The backend searches your own matches for its words (notes, opponent,
court, surface, tags, and won or lost) and sends the question with the 5 best
matches to Claude. The answer comes only from those matches, and they are shown
below it as links.

**Set it up**

1. In the [Claude Console](https://platform.claude.com), create an API key that
   is scoped to one workspace. This needs an account with API credits.
2. **Cap the total cost**, because anyone can register in the deployed app.
   Either use prepaid credit with auto-reload turned off, or set a monthly limit
   at [Spend limits](https://platform.claude.com/spending/spend-limits).
3. Put the key into `backend/.env`, which git ignores, and never into
   `.env.example`. A `.env` from an earlier phase does not have this line yet:

   ```
   ANTHROPIC_API_KEY=your-key
   ```

4. In `backend/`, run `pip install -r requirements.txt` and
   `alembic upgrade head`, then restart the backend.

**Good to know**

- Each user can ask `ASK_DAILY_LIMIT` questions a day (default 20), with at most
  500 characters each. A question counts when it is sent to Claude, also if the
  call then fails.
- Claude sees at most 5 matches, so it cannot count over the whole journal.
- The search looks for shared words. A question like "How do I get better?"
  shares none with most notes; name an opponent, court, surface or tag instead.
- "Won" and "lost" come from the score, with your own games first (`6-4` is a
  set you won).
- Your question and the matches found, with their notes, are sent to Anthropic.
  Your email is not.
- `ANTHROPIC_MODEL` changes the model (default `claude-haiku-5-5`).

**When it does not work**

| Message                                          | What to do                         |
|--------------------------------------------------|------------------------------------|
| I found nothing about this in your journal       | use other words; Claude was not asked |
| You have reached the daily limit of questions    | wait until tomorrow or raise `ASK_DAILY_LIMIT` |
| Your question could not be answered right now    | look for `Claude API failed` in the backend's log: status 401 means a wrong key, 402 a billing problem such as no credit, 429 a rate or spend limit |
| Asking questions is not set up on this server    | set `ANTHROPIC_API_KEY` and restart the backend |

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

# MCP server: needs neither the database nor the API
cd mcp_server
.venv/bin/python -m pytest
```

The backend tests only use `TEST_DATABASE_URL` (the `tennis_journal_test`
database). They refuse to start if it is missing or the same as
`DATABASE_URL`, so they never touch your development data. They run the
migrations on the test database themselves and empty its tables before each
test.

No test needs an API key or calls the Claude API, even if `backend/.env` has a
real key.

## CI

GitHub Actions (`.github/workflows/ci.yml`) runs on every pull request and
every push to `main`: the backend tests on Python 3.12 against a PostgreSQL
service, the MCP server's tests on Python 3.12, and `npm ci`, `npm test` and
`npm run build` on Node 22. It needs no secrets.

## Project docs

- [specs/mission.md](specs/mission.md): what the app is for
- [specs/tech-stack.md](specs/tech-stack.md): stack, data model, API and
  rules
- [specs/roadmap.md](specs/roadmap.md): the ten phases
- `specs/YYYY-MM-DD-<name>/`: requirements, plan and validation for each
  phase
