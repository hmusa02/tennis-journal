# Phase 2: Database schema — validation

The branch can be merged only when every box is checked.

## Spec and constitution

- [ ] `requirements.md`, `plan.md` and `validation.md` exist and match what
      was built.
- [ ] `tech-stack.md` reflects the phase's decisions (checks, composite
      foreign keys, case-insensitive names, indexes, demo user).
- [ ] Every task group in `plan.md` is one commit on the branch.

## Migration

- [ ] There is exactly one migration, and it creates the six tables.
- [ ] `alembic upgrade head`, `alembic downgrade base` and `alembic upgrade
      head` run cleanly on the dev database.
- [ ] In `psql`, `\d` for each table shows every column, type, nullability,
      default and constraint from `requirements.md`, with the same names.
- [ ] The models and the migration agree (the `compare_metadata` test
      passes).

## Constraints (automated tests)

- [ ] Unique email, and lowercase/trimmed email.
- [ ] Trimmed, non-empty names; lowercase tag names.
- [ ] Unique names per user (opponents and courts ignoring case), and the
      same name allowed for two users.
- [ ] The surface check.
- [ ] No empty-string score; status always follows score.
- [ ] A match cannot use another user's opponent or court.
- [ ] RESTRICT on opponent and court; CASCADE on `match_tags` for tag and
      match deletes.
- [ ] Deleting a user removes all of their rows and only theirs.
- [ ] `updated_at` changes on update.

## Seed

- [ ] `python -m app.seed` fills the dev database with 1 user, 4 opponents,
      4 courts, 5 tags and 8 matches (6 played, 2 planned, one tomorrow).
- [ ] Running it a second time changes nothing.
- [ ] `APP_ENV=production python -m app.seed` refuses, writes nothing and
      exits with code 1.
- [ ] The seed tests pass (counts, statuses, tags, idempotency, production
      refusal, password hash).

## Tests and CI

- [ ] `pytest` passes locally on Python 3.13 and on Python 3.12.
- [ ] The tests only touch `tennis_journal_test` (the dev database is
      unchanged by a test run).
- [ ] CI is green on the phase 2 pull request.

## README

- [ ] The README covers running the migration and the seed, the demo login,
      the `psql` demo commands, and how to reset the database.
- [ ] A fresh clone, set up by following the README, runs the migration and
      the seed and passes all tests.

## Demo

- [ ] Run `alembic upgrade head` and `python -m app.seed`, then show the
      tables and the seeded rows in `psql`, including a match with two tags.
