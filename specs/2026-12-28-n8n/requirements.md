# Phase 6: Automation (n8n) — requirements

Branch: `phase-06-n8n` · Started: 28 Dec 2026 · Target: 29 Dec 2026

## Goal

A player gets a reminder email the evening before a planned match, sent by
one n8n workflow that runs on the developer's Mac.

## Scope

1. **Endpoint** `GET /api/reminders/tomorrow`, protected by an API key, see
   [Endpoint](#endpoint).
2. **n8n in `docker-compose.yml`**, using the existing `n8n_data` volume, see
   [n8n in Docker](#n8n-in-docker).
3. **One workflow**, exported to `automations/match-reminder.json` without
   secrets, see [Workflow](#workflow).
4. **Database image** `postgres:17` instead of `pgvector/pgvector:pg17` in
   `docker-compose.yml`, `ci.yml` and the README, as planned in
   `roadmap.md`.
5. **Tests** and a README section on importing and running the workflow.

## Out of scope

- Calling the deployed API. Phase 9 changes the URL and exports again.
- A record of sent reminders. There is no table for it, so a second run on
  the same day sends the emails again.
- Repeating a missed run, reminder settings per user, and unsubscribing.
- Notes and tags in the email, HTML emails, other languages.
- Any frontend change, migration or new library.

## Endpoint

`GET /api/reminders/tomorrow` with the header `X-API-Key`.

| Case                                        | Answer                              |
|---------------------------------------------|-------------------------------------|
| the key is right                            | 200 and a list, `[]` if no matches  |
| the header is missing or the key is wrong   | 401 `Invalid or missing API key`    |
| `REMINDER_API_KEY` is empty on the server   | 401 for every request               |
| a user's bearer token instead of the key    | 401                                 |

One item per match, across **all** users, sorted by match id:

```json
[{"email": "ana@example.com", "opponent": "Marko", "court": "City Clay Court",
  "surface": "clay", "match_date": "2026-12-29"}]
```

- Only matches with the status `planned` and `match_date` = tomorrow.
- "Tomorrow" is the day after today in `APP_TIMEZONE`, not in UTC or in the
  server's own timezone.
- No notes, tags, scores or ids.

### Settings (`backend/.env`)

| Variable           | Rule                                                           |
|--------------------|----------------------------------------------------------------|
| `REMINDER_API_KEY` | optional; empty turns the endpoint off; otherwise at least 32 characters |
| `APP_TIMEZONE`     | default `Europe/Sarajevo`; an unknown name stops the app at startup |

`backend/.env.example` has an **empty** `REMINDER_API_KEY` and the command
that generates one. The real key is only in `backend/.env` and in n8n's
credential store.

## n8n in Docker

- Image `n8nio/n8n:3.7.4`, the version that is already on the Mac.
- It starts only with the profile: `docker compose --profile n8n up -d`. Plain
  `docker compose up -d` starts only the database.
- `n8n_data` is an **external** volume, so Compose never creates or deletes
  it, not even with `docker compose down -v`. A computer without it needs
  `docker volume create n8n_data` once.
- The editor is at http://localhost:5678, published on `127.0.0.1` only.
- It reaches the backend on the Mac at `http://host.docker.internal:8000`.
  Uvicorn keeps its default address and is not opened to the network.

## Workflow

`Match reminder`: Schedule Trigger → Settings → HTTP Request → Send Email

| Node             | What it does                                                      |
|------------------|-------------------------------------------------------------------|
| Schedule Trigger | every day at 18:00, workflow timezone `Europe/Sarajevo`           |
| Settings         | two values: `api_url` and `from_email`                            |
| HTTP Request     | `GET {api_url}/api/reminders/tomorrow` with the Header Auth credential `Tennis Journal API key`; timeout 120 seconds, 5 tries, 5 seconds apart |
| Send Email       | runs once per match, with the existing SMTP credential `SMTP account` |

- **To change the API URL**, edit `api_url` in the Settings node. It is the
  only place that holds it.
- **No matches tomorrow:** the list is empty, so Send Email does not run.
- **An API error** (wrong key, backend not running) fails the run, and no
  email is sent.
- **One failing email** does not stop the others. Send Email itself is not
  retried, because a retry could send the same email twice.

The email is plain text, without n8n's own footer:

```
Subject: Tennis tomorrow: you play Marko

Hi,

You have a tennis match tomorrow, 29 December 2026.

Opponent: Marko
Court: City Clay Court (clay)

Good luck!
Tennis Journal
```

### The export

- It holds only the name, nodes, connections and settings. n8n's own export
  has more, such as owner and instance details, which are removed.
- Credentials appear only by name, without an id. n8n selects credentials
  with the same name and type during the import. `api_url` is the local
  address and `from_email` is `reminders@example.com`, to be replaced after
  the import, so no personal address is in git.
- A test checks all of this on every CI run.

## Decisions

Chosen by the user:

- **18:00**, so that matches added during the day are included.
- **Match facts only.** Whoever has the key can read this list for all
  users, so private notes stay out of it.
- **n8n starts only when asked**, so a fresh clone needs no n8n volume.
- **The seed stays as it is.** It has a match for `demo@example.com` on the
  day after seeding, and that email would bounce. The README says to use an
  account with a real address and to delete that match first.

Checked on 28 Dec 2026 in throwaway containers with n8n 3.7.4:

- **No "if there are matches" node is needed.** After `[]` the next node does
  not run; after two items it runs once for each.
- **`host.docker.internal` reaches a server that listens only on the Mac's
  `127.0.0.1`.**
- **The import in the editor drops the workflow's timezone.** n8n then uses
  `GENERIC_TIMEZONE`, which `docker-compose.yml` sets to `Europe/Sarajevo`. A
  scheduled run started at the right local time while the container's clock
  was on UTC.
- **The API URL cannot come from an environment variable.** n8n refuses
  `$env` in the workflow ("access to env vars denied"), also with
  `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`. Hence the Settings node.
- **The new database image fits the existing volume.** Both images have
  PostgreSQL 17.12 on Debian 13, and no migration uses an extension.

Other decisions:

- **The n8n version is pinned.** A newer n8n would migrate the volume, and
  going back is not supported.
- **The example key is empty**, not `change-me` as `tech-stack.md` had it. A
  copied example then means "off" instead of a key that everyone knows.
- **The reminder service is the one exception to the ownership rule**: it
  reads the matches of all users. It is a separate service function that no
  user token can reach.
- **Plain text email**, because opponent and court names are typed by users
  and would need escaping in HTML.
- **Accepted:** if the Mac sleeps or Docker is off at 18:00, that day's
  reminders are not sent. The workflow can be started by hand.
- **`tech-stack.md` and `roadmap.md` are updated** with these decisions.
