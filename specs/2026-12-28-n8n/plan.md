# Phase 6: Automation (n8n) — plan

Each task group ends in exactly one local commit. Nothing is pushed by
Claude; the user pushes and opens the pull request. Groups 1 to 4 start only
after the user approves this spec.

## 0. Phase spec

- Write `requirements.md`, `plan.md` and `validation.md` in this folder.
- Update `tech-stack.md` (endpoint, n8n, env example) and phase 6 in
  `roadmap.md`.

Commit: `Add phase 6 n8n spec`

## 1. Docker images

- `docker-compose.yml`: the database image `postgres:17`; the `n8n` service
  with its profile, port and the external volume `n8n_data`.
- `ci.yml`: the database image `postgres:17`.
- README: PostgreSQL without pgvector.
- Check: the row counts of the development database are the same before and
  after the change; `docker compose up -d` starts only the database; with the
  profile, n8n opens and still has its SMTP credential and "My workflow".

Commit: `Run n8n in Docker and use the plain PostgreSQL image`

## 2. Reminder endpoint

- `config.py`: `reminder_api_key` (secret) and `app_timezone`, and both in
  `backend/.env.example`.
- `security.py`: `require_reminder_key`, which compares in constant time.
- `services/reminders.py`: the date of tomorrow in a timezone, and the
  planned matches of a day with the player's email.
- `ReminderResponse` in `schemas.py`, `routers/reminders.py`, `main.py`.
- Tests (`tests/test_reminders.py`, `tests/test_config.py`):
  - 401: no header, a wrong key, an empty key, a key with non-ASCII
    characters, a user's bearer token, and every request when the server has
    no key
  - 200: `[]` without matches; exactly the fields of the spec; the matches of
    two users, each with their own email; two matches of one user
  - left out: played matches of tomorrow, and planned ones of today, of the
    day after tomorrow and of the past
  - tomorrow in `APP_TIMEZONE`: just before and after midnight in Sarajevo,
    while it is still the day before in UTC, and at the end of a year
  - settings: a key of 31 characters and an unknown timezone are refused, and
    the error does not show the key; an empty key is accepted
- `tests/test_auth.py` already checks that the endpoint is not open.

Commit: `Add the protected reminder endpoint`

## 3. Workflow

- Build the workflow and save the cleaned export as
  `automations/match-reminder.json`.
- Tests (`backend/tests/test_workflow_export.py`): only the allowed top-level
  keys; the four nodes in order; credentials hold only a name;
  `api_url` and `from_email` are the values from the spec, and no other email
  address is in the file; the URL is in no other node; daily at 18:00 in
  `Europe/Sarajevo`, and the same timezone in `docker-compose.yml`; timeout
  and tries.
- Check, in a throwaway n8n with a local fake SMTP server, so that no real
  email is sent: import the file and run it with no, one and two matches, with
  a wrong key, and with one refused recipient out of two.

Commit: `Add the match reminder workflow`

## 4. README and demo

- README: generate the key, start n8n, import the workflow, choose or create
  the two credentials, set `from_email`, run it by hand, publish it for the
  daily run, change `api_url`, and export it again without secrets. Also the
  Gmail app password, the demo user's match and what happens when the Mac
  sleeps.
- The user puts the key into `backend/.env` and n8n, and runs the demo from
  `roadmap.md` with a real address.
- `CLAUDE.md`: current state, commands, and the exception to the ownership
  rule.
- Tick `validation.md` and mark phase 6 as done in `roadmap.md`.

Commit: `Document the reminder workflow and mark phase 6 as done`
