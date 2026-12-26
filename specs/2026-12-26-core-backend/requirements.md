# Phase 4: Core backend — requirements

Branch: `phase-04-core-backend` · Started: 26 Dec 2026 · Target: 31 Dec 2026

## Goal

A logged-in user can create, read, update and delete their opponents,
courts, tags and matches through a validated and tested API. The rules live
in a services layer that later phases reuse.

## Scope

1. **API**: five endpoints each for `/api/opponents`, `/api/courts`,
   `/api/tags` and `/api/matches`, see [API](#api).
2. **Services** (`backend/app/services/`): ownership, the status rule and
   the conflict rules, see [Services layer](#services-layer).
3. **Validation** of every request body and id, see
   [Validation](#validation).
4. **Tests** for every endpoint's success path and error codes, and the
   README.

## Out of scope

- Any frontend work (phase 5).
- Reminders (phase 6), the MCP server (phase 7), embeddings and `/api/ask`
  (phase 8).
- Filters, search and pagination on lists.
- `PATCH` and bulk endpoints.
- Any database change. The phase 2 tables are enough, so there is no
  migration. No new library either.
- Moving the phase 3 auth code into services.

## API

Every endpoint needs a bearer token (401 without one).

| Method | Path                  | Success      | Errors             |
|--------|-----------------------|--------------|--------------------|
| GET    | `/api/opponents`      | 200 list     | 401                |
| POST   | `/api/opponents`      | 201 opponent | 401, 409, 422      |
| GET    | `/api/opponents/{id}` | 200 opponent | 401, 404, 422      |
| PUT    | `/api/opponents/{id}` | 200 opponent | 401, 404, 409, 422 |
| DELETE | `/api/opponents/{id}` | 204 empty    | 401, 404, 409, 422 |

Courts are the same. Tags are the same, but DELETE has no 409. Matches are
the same, but nothing returns 409.

| Item     | Request body                                                     | Response                 |
|----------|------------------------------------------------------------------|--------------------------|
| opponent | `{name}`                                                         | `{id, name}`             |
| court    | `{name, surface}`                                                | `{id, name, surface}`    |
| tag      | `{name}`                                                         | `{id, name}`             |
| match    | `{opponent_id, court_id, match_date, score?, notes?, tag_ids?}`  | see below                |

A match response is `{id, match_date, score, notes, status, opponent, court,
tags, created_at, updated_at}`, with the opponent, court and tags in the
shapes above.

**Order.** Opponents, courts and tags are sorted by name, ignoring case.
Matches are sorted by `match_date`, newest first, and by `id`, newest first,
on the same day. The tags inside a match are sorted by name.

### Matches

- **Status**: `played` if there is a score, `planned` if not, on create and
  on update. A `status` sent by the client is ignored.
- **PUT replaces the whole match.** A missing `score` or `notes` becomes
  `null`, and missing `tag_ids` removes all tags. So a PUT without a score
  turns a played match back into planned.
- A score is accepted on any date, also in the future.
- `updated_at` changes on every PUT, also when only the tags change.
- Deleting a match removes its tag links. The tags stay.

### Ownership

- Every query filters by the current user's id.
- Another user's item returns the same **404** as one that does not exist.
- `opponent_id`, `court_id` or `tag_ids` in a match body that belong to
  another user return the same **422** as ids that do not exist.
- Two users can use the same names.

### Errors

| Status | When                                  | `detail`                                             |
|--------|---------------------------------------|------------------------------------------------------|
| 404    | not found, or another user's          | `Opponent not found` (or Court, Tag, Match)          |
| 409    | the name is taken                     | `You already have an opponent with this name` (or `a court`, `a tag`) |
| 409    | delete while matches use it           | `This opponent has matches and cannot be deleted` (or `This court`) |
| 422    | invalid body or path id               | FastAPI's standard list                              |
| 422    | unknown or another user's id in a match | the same list shape, see below                     |

An unknown id uses the list shape so that phase 5 can show it next to the
right field:

```json
{"detail": [{"type": "unknown_id", "loc": ["body", "opponent_id"], "msg": "Opponent not found"}]}
```

When several things are wrong, the order is: 401, 422 for the format, 404,
422 for unknown ids, 409.

## Validation

| Field         | Rule                                                                  |
|---------------|-----------------------------------------------------------------------|
| opponent and court `name` | required, trimmed, 1 to 100 characters                    |
| tag `name`    | required, trimmed, lowercase, 1 to 30 characters after that           |
| `surface`     | required, one of `hard`, `clay`, `grass`, `carpet`                    |
| `match_date`  | required, a valid date (`YYYY-MM-DD`)                                 |
| `score`       | optional, trimmed; empty → `null`; otherwise the score format below   |
| `notes`       | optional, trimmed; empty → `null`; at most 2000 characters after that |
| `tag_ids`     | optional list, default `[]`; repeated ids count once                  |
| every id      | an integer from 1 to 2147483647, in the path and in the body          |

- **Score format**: one to five sets separated by single spaces, for example
  `6-4 3-6 7-6(5)`, as in `tech-stack.md`. Only the digits 0 to 9 count, so
  the regex uses `[0-9]` (`\d` also accepts, for example, Arabic digits). It
  checks the format, not tennis rules: `9-0` is accepted.
- **Text** with a NUL character (`\u0000`) is refused, because PostgreSQL
  cannot store it.

## Services layer

```
router  → reads the request, calls one service function, returns the result
service → ownership, status rule, conflicts, commit
models  → tables
```

- `services/opponents.py`, `courts.py`, `tags.py` and `matches.py`, each
  with `list_…`, `get_…`, `create_…`, `update_…` and `delete_…`.
- Every function takes the session and the `user_id` first, for example
  `create_match(db, user_id, data)`. There is no way to call one without
  saying whose data it is.
- Services know nothing about HTTP. They raise `NotFoundError`,
  `ConflictError` or `UnknownIdError` (`services/errors.py`), and handlers in
  `main.py` turn these into 404, 409 and 422.
- What opponents, courts and tags share (get an owned row, list by name,
  save with a duplicate check) is in `services/common.py` as plain
  functions. No generic CRUD class.
- Later use: RAG (phase 8) calls the match service directly and adds the
  embedding step there. The MCP server (phase 7) uses the services through
  the REST API.

## Decisions

- **The MCP server stays a REST client** (chosen by the user), as in
  `tech-stack.md`. It gets the same rules through the API and also works
  against the deployed app.
- **PUT replaces everything** (chosen by the user), so POST and PUT share
  one schema. Clients must send the full match, or they lose the fields they
  left out.
- **A score with a future date is accepted** (chosen by the user). The
  status depends only on the score, and "today" would need the player's
  timezone.
- **Conflicts are caught from the database constraints**, not from a query
  before the write, as for emails in phase 3. Two requests at the same
  moment cannot cause a duplicate or a 500.
- **Ids are limited to PostgreSQL's integer range.** Checked: a larger id
  makes the query fail, which would be a 500. NUL characters do the same.
- **The tag length is checked after lowercasing.** Checked: `İ` becomes two
  characters, so 30 of them would not fit the column.
- **`updated_at` is set by the service.** SQLAlchemy only updates it when a
  column of `matches` changes, and a change of tags touches only
  `match_tags`.
- **The match list loads opponents, courts and tags together**, so the
  number of queries does not grow with the number of matches.
- **Accepted:** if an opponent, court or tag is deleted in the instant
  between the check and the save of a match, the request can fail with a 500.
  The database refuses the write, so nothing is corrupted.
- **`tech-stack.md` and `roadmap.md` are updated** with the services layer,
  the PUT rule, the score regex, the id range and the 422 for unknown ids.
