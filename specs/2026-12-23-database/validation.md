# Phase 2: Database schema — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run (23 Dec 2026). Python 3.12 was
checked in a `python:3.12-slim` container, also against a fresh PostgreSQL
service set up like CI.
The green CI run on the pull request was confirmed by the user.

## Spec and constitution

- [x] `requirements.md`, `plan.md` and `validation.md` exist and match what
      was built.
- [x] `tech-stack.md` reflects the phase's decisions (checks, composite
      foreign keys, case-insensitive names, indexes, demo user).
- [x] Every task group in `plan.md` is one commit on the branch.

## Migration

- [x] There is exactly one migration, and it creates the six tables.
- [x] `alembic upgrade head`, `alembic downgrade base` and `alembic upgrade
      head` run cleanly on the dev database.
- [x] In `psql`, `\d` for each table shows every column, type, nullability,
      default and constraint from `requirements.md`, with the same names.
- [x] The models and the migration agree (the `compare_metadata` test
      passes).

## Constraints (automated tests)

- [x] Unique email, and lowercase/trimmed email.
- [x] Trimmed, non-empty names; lowercase tag names.
- [x] Unique names per user (opponents and courts ignoring case), and the
      same name allowed for two users.
- [x] The surface check.
- [x] No empty-string score; status always follows score.
- [x] A match cannot use another user's opponent or court.
- [x] RESTRICT on opponent and court; CASCADE on `match_tags` for tag and
      match deletes.
- [x] Deleting a user removes all of their rows and only theirs.
- [x] `updated_at` changes on update.

## Seed

- [x] `python -m app.seed` fills the dev database with 1 user, 4 opponents,
      4 courts, 5 tags and 8 matches (6 played, 2 planned, one tomorrow).
- [x] Running it a second time changes nothing.
- [x] `APP_ENV=production python -m app.seed` refuses, writes nothing and
      exits with code 1.
- [x] The seed tests pass (counts, statuses, tags, idempotency, production
      refusal, password hash).

## Tests and CI

- [x] `pytest` passes locally on Python 3.13 and on Python 3.12.
- [x] The tests only touch `tennis_journal_test` (the dev database is
      unchanged by a test run).
- [x] CI is green on the phase 2 pull request.

## README

- [x] The README covers running the migration and the seed, the demo login,
      the `psql` demo commands, and how to reset the database.
- [x] A fresh clone, set up by following the README, runs the migration and
      the seed and passes all tests.

## Demo

- [x] Run `alembic upgrade head` and `python -m app.seed`, then show the
      tables and the seeded rows in `psql`, including a match with two tags.
