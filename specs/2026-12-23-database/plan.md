# Phase 2: Database schema — plan

Each task group ends in exactly one local commit. Nothing is pushed by
Claude; the user pushes and opens the pull request.

## 0. Phase spec

- Write `requirements.md`, `plan.md` and `validation.md` in this folder.
- Update `tech-stack.md`: the extra check constraints, composite foreign
  keys, case-insensitive unique names, the indexes, and the seed's demo
  user (also as the `mcp_server/.env.example` values).

Commit: `Add phase 2 database spec`

## 1. Models, migration and schema tests

- `app/database.py`: naming convention on `Base.metadata`.
- `app/models.py`: `User`, `Opponent`, `Court`, `Tag`, `Match`,
  `match_tags`, the relationships the seed and phase 4 need
  (`Match.opponent`, `Match.court`, `Match.tags`), and `match_status(score)`.
- `alembic revision --autogenerate -m "Create application tables"`, then
  review it by hand against `requirements.md` (functional unique indexes,
  check constraints, composite foreign keys, `ON DELETE` rules, a full
  `downgrade`).
- `tests/conftest.py`: session fixture that runs `alembic upgrade head` on
  the test database, an autouse fixture that truncates all six tables before
  each test, and a `db` session fixture.
- Tests:
  - `tests/test_alembic.py`: `downgrade base` drops all six tables and
    `upgrade head` creates them again; the models and the migration agree
    (`compare_metadata` is empty).
  - `tests/test_schema.py`, one test per rule, each asserting the
    constraint name in the error:
    - unique email; email not lowercase or padded is refused
    - opponent, court and tag names: empty or padded is refused; a tag name
      in upper case is refused
    - duplicate opponent and court names for one user are refused ignoring
      case; the same name for two users is allowed; duplicate tag name is
      refused
    - invalid surface is refused
    - empty-string score is refused; `played` without a score and `planned`
      with a score are refused; `match_status` returns the right value
    - a match with another user's opponent or court is refused
    - deleting an opponent or court with matches is refused; without
      matches it works
    - deleting a tag removes its links and keeps the match; deleting a
      match removes its links
    - deleting a user removes all their opponents, courts, tags, matches
      and links, and leaves other users' rows alone
    - `updated_at` changes when a match is updated
- Check: `pytest` passes; `alembic upgrade head`, `alembic downgrade base`
  and `alembic upgrade head` run on the dev database; `\d+` in `psql` shows
  the constraints with the names from `requirements.md`.

Commit: `Add models and migration for the six application tables`

## 2. Password hashing

- `app/security.py`: `hash_password(password) -> str` with bcrypt.
- Tests (`tests/test_security.py`): the hash verifies with
  `bcrypt.checkpw`, does not contain the password, and two hashes of the
  same password differ (salt); a password over 72 bytes is refused, not
  truncated (so phase 3 validates the byte length).

Commit: `Add bcrypt password hashing`

## 3. Seed

- `app/seed.py`: `seed(db, today) -> bool` inserts the demo data in one
  transaction and returns `False` when the demo user already exists;
  `main()` refuses when `APP_ENV=production` (message, exit code 1) and
  otherwise runs `seed` on `SessionLocal` and prints the result.
- Tests (`tests/test_seed.py`, on the test database):
  - the counts are 1 user, 4 opponents, 4 courts, 5 tags, 8 matches
  - 6 matches are played with a score, 2 are planned without one, one of
    them dated tomorrow
  - at least one match has exactly two tags; every surface is used
  - running it twice changes nothing (same counts, returns `False`)
  - `main()` with `APP_ENV=production` exits with code 1 and never opens a
    session
  - the demo user's password verifies with `bcrypt.checkpw`
- Check: `python -m app.seed` twice on the dev database (second run says
  nothing to do); `APP_ENV=production python -m app.seed` exits with 1.

Commit: `Add idempotent development seed`

## 4. README and demo

- README: run the migration and the seed, the demo login, the `psql`
  commands for the demo (`\dt`, `\d matches`, a query showing a match with
  its two tags), and `docker compose down -v` to reset.
- Check: the demo from `roadmap.md` on the dev database, and a fresh clone
  set up by following the README.

Commit: `Document migrations, seed and demo data in README`
