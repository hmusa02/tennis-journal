# Roadmap

The roadmap is built from small vertical slices. Each phase touches backend,
frontend and tests only as much as it needs, and ends with a short demo.
Phases 1–5 are the MVP. Phases 6–9 add the future features from
[mission.md](mission.md).

Every phase is done only when:

- its pytest tests pass (`pytest` from `backend/`)
- its demo works as described
- the README is updated if setup or run steps changed

---

## Phase 1: Project skeleton

**Goal:** everything runs locally, with no features yet.

- `docker-compose.yml` with PostgreSQL, `db/init.sql` for the test database,
  and the root `.env.example`.
- A FastAPI app with CORS, settings from env, `GET /api/health`, and Alembic
  initialised (no tables yet).
- A Vite + React app with React Router, an empty `services/api.js`, and a
  placeholder page that calls `/api/health`.
- `backend/.env.example`, `frontend/.env.example`, and a README with run
  instructions.
- Test: the health endpoint returns 200.

**Demo:** run `docker compose up`, the backend and the frontend. The page
shows "API: ok".

## Phase 2: Register and login

**Goal:** a user can create an account, log in and log out.

- `users` table and its migration.
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, plus
  bcrypt hashing, JWT and the `get_current_user` dependency.
- `authStore` (token persisted), the auth calls in `api.js`, an `AuthPage`
  with a login/register toggle, a route guard, and a logout button.
- Loading and error states on the auth form (wrong password, email taken).
- Tests: register 201/409/422, login 200/401, `/me` 200/401.

**Demo:** register, get redirected to an empty home page, log out, then log
in again.

## Phase 3: Add and list matches

**Goal:** a logged-in user can add matches and see them.

- `matches` table and its migration.
- `POST /api/matches` and `GET /api/matches`, with the status rule (planned
  without a score, played with one).
- `matchStore`, the match calls in `api.js`, `MatchListPage` (newest first,
  status badge, empty state), and `MatchFormPage` in add mode.
- Tests: create 201/422, status rule, list returns only the current user's
  matches.

**Demo:** add a planned match and a played match on a phone-width screen.
Both appear in the list with the right status.

## Phase 4: Edit and delete matches

**Goal:** full CRUD with strict ownership.

- `GET`, `PUT` and `DELETE /api/matches/{id}`, returning 404 for another
  user's match.
- `MatchFormPage` in edit mode (the same form, prefilled), and delete with a
  confirmation step.
- Tests: update 200/404/422, delete 204/404, user B cannot read, change or
  delete user A's match, and clearing the score sets the status back to
  planned.

**Demo:** add a score to a planned match and watch it become played. Delete
a match. Show that a second account cannot see the first account's matches.

## Phase 5: MVP polish

**Goal:** the MVP is pleasant to use on a phone and easy to run.

- Review loading, error and empty states on all three screens, and add an
  auto-logout and redirect on 401 (expired token).
- Mobile-first pass: layout from 360px up, 44px touch targets, readable
  forms, and a desktop layout through media queries.
- Clear validation messages from the API shown next to the right fields.
- A final README check: a fresh clone runs by following it step by step.

**Demo:** the full flow on a phone and on a desktop, starting from a fresh
clone.

---

## Phase 6: n8n match reminders

**Goal:** players get a reminder before a planned match.

- n8n added to docker compose.
- A small backend endpoint protected by an API key returns tomorrow's planned
  matches with the player's email.
- An n8n workflow runs once a day and sends a reminder email per match. The
  workflow export is committed to the repo.
- Tests: the endpoint returns 401 without the key and only planned matches
  for tomorrow.

**Demo:** create a planned match for tomorrow, trigger the workflow manually,
and receive the reminder.

## Phase 7: Ask about my game (RAG)

**Goal:** players ask questions and get answers from their own match notes.

- Match notes are embedded and stored when a match is created or updated, and
  removed when it is deleted.
- `POST /api/ask` answers a question using only the current user's notes.
- A small "Ask" box on the match list screen (no new screen).
- Tests: retrieval never returns another user's notes, and the endpoint
  returns 401 without a token.

**Demo:** log a few matches with notes, then ask "What do I struggle with on
clay?"

## Phase 8: MCP tool

**Goal:** an AI assistant can use the journal on the player's behalf.

- An MCP server with tools such as `list_matches`, `add_match` and
  `update_match`, calling the REST API with the user's token.
- Setup instructions for connecting it to an MCP client.
- Tests: each tool maps to the right API call and handles errors.

**Demo:** ask an assistant "Log a match against Ana tomorrow on clay" and see
it appear in the app.

## Phase 9: Terraform deploy

**Goal:** the app runs in the cloud from code.

- Terraform for the database, backend, frontend hosting and the secrets
  configuration (the provider is chosen at the start of the phase).
- Production `CORS_ORIGINS`, `JWT_SECRET` and `DATABASE_URL` come from
  secrets, never from committed files.
- README section: how to `terraform plan`, `apply` and `destroy`.

**Demo:** run `terraform apply`, open the public URL, register, and log a
match.
