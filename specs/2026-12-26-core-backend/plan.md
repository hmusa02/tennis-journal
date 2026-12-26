# Phase 4: Core backend — plan

Each task group ends in exactly one local commit. Nothing is pushed by
Claude; the user pushes and opens the pull request. Groups 1 to 4 start only
after the user approves this spec.

## 0. Phase spec

- Write `requirements.md`, `plan.md` and `validation.md` in this folder.
- Update `tech-stack.md` (services layer, PUT rule, score regex, id range,
  unknown ids) and phase 4 in `roadmap.md`.

Commit: `Add phase 4 core backend spec`

## 1. Services base and opponents

- `app/services/errors.py`: `NotFoundError`, `ConflictError`,
  `UnknownIdError`, and their handlers in `main.py`.
- `app/services/common.py`: get an owned row, list by name, save with a
  duplicate check.
- `app/schemas.py`: the shared id and name types, `OpponentRequest`,
  `OpponentResponse`.
- `app/services/opponents.py` and `app/routers/opponents.py`.
- `tests/conftest.py`: `other_user` and `other_auth_headers` fixtures.
- Tests (`tests/test_opponents.py`):
  - create 201, get 200, list 200 (empty, and sorted ignoring case), update
    200, delete 204 and then 404
  - the name is trimmed; 100 characters are accepted
  - 422: missing, `null`, empty, only spaces, 101 characters, a NUL
    character; path ids `abc`, `0` and `2147483648`
  - 409: the same name, also in another letter case, on create and on
    update; changing only the letter case of its own name works
  - 409 on delete with a match, and the opponent is still there
  - user B: 404 on GET, PUT and DELETE of user A's opponent, which stays
    unchanged; it is not in B's list; B can use the same name

Commit: `Add opponents API with a services layer`

## 2. Courts and tags

- Schemas, `services/courts.py`, `services/tags.py`, `routers/courts.py` and
  `routers/tags.py`.
- Tests (`tests/test_courts.py`, `tests/test_tags.py`): the same cases as
  for opponents, plus:
  - courts: each of the four surfaces is accepted; an unknown, missing or
    uppercase surface returns 422
  - tags: the name is stored lowercase; `Serve` after `serve` returns 409;
    30 characters are accepted, 31 and 30 × `İ` return 422; deleting a tag
    returns 204 and removes it from its matches, which stay

Commit: `Add courts and tags API`

## 3. Matches

- `MatchRequest` and `MatchResponse`, `services/matches.py` (uses the
  existing `match_status`) and `routers/matches.py`.
- Tests (`tests/test_matches.py`):
  - create 201 with the full nested response, and with only the required
    fields; get, list, update and delete
  - list order: newest first, and by id on the same day; the number of
    queries is the same for one match and for several
  - tags: none, several (sorted by name), repeated ids, changed and removed
    through PUT
  - status: planned without a score, played with one, planned again after
    `null`, `""` or a missing score; a `status` in the body is ignored; a
    score with a future date is accepted
  - PUT without `notes` and `tag_ids` clears them; `updated_at` changes also
    when only the tags change
  - score: valid formats (one set, five sets, tiebreaks, spaces around);
    422 for six sets, double spaces, letters, `6:4`, Arabic digits
  - notes: 2000 characters accepted, 2001 refused, only spaces → `null`
  - 422: missing fields, an invalid date, `tag_ids: null`, ids out of range
  - 422 with the right `loc` for an unknown opponent, court and tag, and the
    same for user A's ids sent by user B, on create and on update; nothing
    is saved
  - user B: 404 on GET, PUT and DELETE of user A's match, which stays
    unchanged; it is not in B's list
  - deleting a match keeps its opponent, court and tags
- `tests/test_auth.py` already checks that every new endpoint returns 401
  without a token.

Commit: `Add matches API with tags and status rule`

## 4. README and demo

- README: what the API can do now, and a short Swagger walkthrough.
- `CLAUDE.md`: the services layer in the backend architecture.
- Check: the demo from `roadmap.md` against the dev server, with two users.
- Tick `validation.md` and mark phase 4 as done in `roadmap.md`.

Commit: `Document the core API and mark phase 4 as done`
