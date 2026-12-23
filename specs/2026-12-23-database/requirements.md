# Phase 2: Database schema — requirements

Branch: `phase-02-database` · Started: 23 Dec 2026 · Target: 27 Dec 2026

## Goal

All six application tables exist, created by one Alembic migration, with
the keys and constraints below, and a development seed fills them with demo
data.

## Scope

1. **Models** (`backend/app/models.py`): `User`, `Opponent`, `Court`, `Tag`,
   `Match` and the `match_tags` association table, on `Base` from
   `app/database.py`. `Base.metadata` gets a naming convention so every
   constraint has the predictable name used below.
2. **One migration** (`backend/alembic/versions/`): creates the six tables
   with every column, key, index and constraint listed in
   [Database design](#database-design). `downgrade` drops them all.
3. **`hash_password`** in `backend/app/security.py` (bcrypt). Nothing else
   from security; the rest comes in phase 3.
4. **Seed** (`backend/app/seed.py`, run as `python -m app.seed`): see
   [Seed data](#seed-data).
5. **Test setup** (`backend/tests/conftest.py`): the phase 1 guard stays.
   Once per test session, `alembic upgrade head` runs on
   `TEST_DATABASE_URL`. Before each test, all six tables are emptied
   (`TRUNCATE ... RESTART IDENTITY CASCADE`), so a crashed earlier run
   cannot leak rows into the next one. A `db` fixture gives a session
   on the test database.
6. **README:** how to run the migration and the seed, the demo login, and
   how to look at the data in `psql`.

## Out of scope

- API endpoints, Pydantic schemas and routers (phases 3 and 4).
- JWT, `verify_password` and `get_current_user` (phase 3).
- Score format validation (the regex) and the notes length limit: they are
  checked by Pydantic in phase 4, not by the database.
- `note_embeddings` and the pgvector extension (phase 8).
- Any change to the frontend.

## Database design

All tables use PostgreSQL types. `serial` means an auto-incrementing
`integer`. Every timestamp is `timestamptz` with default `now()`. "Trimmed"
means `btrim(x) = x AND x <> ''`: no leading or trailing spaces and not
empty.

### Diagram

```
users 1──* opponents 1──* matches *──1 courts *──1 users
users 1──* tags      1──* match_tags *──1 matches
users 1──* matches
```

Every opponent, court, tag and match belongs to one user. A match points to
an opponent and a court **of the same user** (composite foreign keys).

### `users`

| Column          | Type         | Null | Default | Notes                         |
|-----------------|--------------|------|---------|-------------------------------|
| `id`            | serial       | no   | auto    | primary key                   |
| `email`         | varchar(255) | no   |         | stored lowercase and trimmed  |
| `password_hash` | varchar(255) | no   |         | bcrypt hash                   |
| `created_at`    | timestamptz  | no   | `now()` |                               |

| Constraint                 | Kind        | Definition                                   |
|----------------------------|-------------|----------------------------------------------|
| `pk_users`                 | primary key | `(id)`                                       |
| `uq_users_email`           | unique      | `(email)`                                    |
| `ck_users_email_normalized`| check       | `email = lower(btrim(email)) AND email <> ''` |

Because emails are always lowercase, `uq_users_email` is also unique
ignoring case.

### `opponents`

| Column       | Type         | Null | Default | Notes                         |
|--------------|--------------|------|---------|-------------------------------|
| `id`         | serial       | no   | auto    | primary key                   |
| `user_id`    | integer      | no   |         | owner                         |
| `name`       | varchar(100) | no   |         | trimmed, stored as typed      |
| `created_at` | timestamptz  | no   | `now()` |                               |

| Constraint                       | Kind         | Definition                                                     |
|----------------------------------|--------------|----------------------------------------------------------------|
| `pk_opponents`                   | primary key  | `(id)`                                                         |
| `fk_opponents_user_id_users`     | foreign key  | `(user_id) → users(id) ON DELETE CASCADE`                      |
| `uq_opponents_id_user_id`        | unique       | `(id, user_id)`, target of the composite FK from `matches`     |
| `uq_opponents_user_id_lower_name`| unique index | `(user_id, lower(name))`: "Ana" and "ana" clash for one user   |
| `ck_opponents_name_trimmed`      | check        | `btrim(name) = name AND name <> ''`                            |

### `courts`

| Column       | Type         | Null | Default | Notes                                   |
|--------------|--------------|------|---------|-----------------------------------------|
| `id`         | serial       | no   | auto    | primary key                             |
| `user_id`    | integer      | no   |         | owner                                   |
| `name`       | varchar(100) | no   |         | trimmed, stored as typed                |
| `surface`    | varchar(10)  | no   |         | `hard`, `clay`, `grass` or `carpet`     |
| `created_at` | timestamptz  | no   | `now()` |                                         |

| Constraint                    | Kind         | Definition                                                  |
|-------------------------------|--------------|-------------------------------------------------------------|
| `pk_courts`                   | primary key  | `(id)`                                                      |
| `fk_courts_user_id_users`     | foreign key  | `(user_id) → users(id) ON DELETE CASCADE`                   |
| `uq_courts_id_user_id`        | unique       | `(id, user_id)`, target of the composite FK from `matches`  |
| `uq_courts_user_id_lower_name`| unique index | `(user_id, lower(name))`                                    |
| `ck_courts_name_trimmed`      | check        | `btrim(name) = name AND name <> ''`                         |
| `ck_courts_surface`           | check        | `surface IN ('hard', 'clay', 'grass', 'carpet')`            |

### `tags`

| Column       | Type        | Null | Default | Notes                         |
|--------------|-------------|------|---------|-------------------------------|
| `id`         | serial      | no   | auto    | primary key                   |
| `user_id`    | integer     | no   |         | owner                         |
| `name`       | varchar(30) | no   |         | trimmed, stored lowercase     |
| `created_at` | timestamptz | no   | `now()` |                               |

| Constraint                 | Kind        | Definition                                    |
|----------------------------|-------------|-----------------------------------------------|
| `pk_tags`                  | primary key | `(id)`                                        |
| `fk_tags_user_id_users`    | foreign key | `(user_id) → users(id) ON DELETE CASCADE`     |
| `uq_tags_user_id_name`     | unique      | `(user_id, name)`                             |
| `ck_tags_name_normalized`  | check       | `name = lower(btrim(name)) AND name <> ''`    |

### `matches`

| Column        | Type        | Null | Default | Notes                                          |
|---------------|-------------|------|---------|------------------------------------------------|
| `id`          | serial      | no   | auto    | primary key                                    |
| `user_id`     | integer     | no   |         | owner                                          |
| `opponent_id` | integer     | no   |         | an opponent of the same user                   |
| `court_id`    | integer     | no   |         | a court of the same user                       |
| `match_date`  | date        | no   |         |                                                |
| `score`       | varchar(50) | yes  |         | e.g. `6-4 3-6 7-6(5)`; `null` when not played  |
| `notes`       | text        | yes  |         | max 2000 characters (checked by Pydantic)      |
| `status`      | varchar(10) | no   |         | `planned` or `played`, set by the server       |
| `created_at`  | timestamptz | no   | `now()` |                                                |
| `updated_at`  | timestamptz | no   | `now()` | set to `now()` on every ORM update             |

| Constraint                          | Kind        | Definition                                                                                   |
|-------------------------------------|-------------|----------------------------------------------------------------------------------------------|
| `pk_matches`                        | primary key | `(id)`                                                                                       |
| `fk_matches_user_id_users`          | foreign key | `(user_id) → users(id) ON DELETE CASCADE`                                                    |
| `fk_matches_opponent_id_opponents`  | foreign key | `(opponent_id, user_id) → opponents(id, user_id) ON DELETE RESTRICT`                         |
| `fk_matches_court_id_courts`        | foreign key | `(court_id, user_id) → courts(id, user_id) ON DELETE RESTRICT`                               |
| `ck_matches_score_not_empty`        | check       | `score IS NULL OR score <> ''`                                                               |
| `ck_matches_status_follows_score`   | check       | `(score IS NULL AND status = 'planned') OR (score IS NOT NULL AND status = 'played')`        |
| `ix_matches_user_id_match_date`     | index       | `(user_id, match_date)`, for "my matches, newest first"                                      |
| `ix_matches_opponent_id`            | index       | `(opponent_id)`, for the RESTRICT check and "does this opponent have matches"                |
| `ix_matches_court_id`               | index       | `(court_id)`, the same for courts                                                            |

### `match_tags`

| Column     | Type    | Null | Default | Notes |
|------------|---------|------|---------|-------|
| `match_id` | integer | no   |         |       |
| `tag_id`   | integer | no   |         |       |

| Constraint                     | Kind        | Definition                                  |
|--------------------------------|-------------|---------------------------------------------|
| `pk_match_tags`                | primary key | `(match_id, tag_id)`                        |
| `fk_match_tags_match_id_matches`| foreign key | `(match_id) → matches(id) ON DELETE CASCADE`|
| `fk_match_tags_tag_id_tags`    | foreign key | `(tag_id) → tags(id) ON DELETE CASCADE`     |
| `ix_match_tags_tag_id`         | index       | `(tag_id)`, for deleting a tag              |

### What happens on delete

| Delete …                       | Result                                                           |
|--------------------------------|------------------------------------------------------------------|
| a user                         | their opponents, courts, tags, matches and tag links are deleted |
| an opponent or court with matches | refused (`RESTRICT`); the API turns this into 409 in phase 4  |
| an opponent or court without matches | deleted                                                    |
| a tag                          | its links are deleted; the matches stay                          |
| a match                        | its tag links are deleted                                        |

## Seed data

`python -m app.seed` (from `backend/`, against `DATABASE_URL`):

- **Refuses in production:** when `APP_ENV=production` it prints an error,
  writes nothing and exits with code 1.
- **Idempotent:** if the demo user already exists it prints that there is
  nothing to do and changes nothing. Otherwise it inserts everything in one
  transaction, so a failed run leaves no partial data.
- **Demo user:** `demo@example.com`, password `tennis-demo` (development
  only; documented in the README).
- **Opponents (4):** Ana, Marko, Lejla, Emir.
- **Courts (4):** City Clay Court (clay), Club Hard Court (hard), Park Grass
  Court (grass), Indoor Carpet Hall (carpet).
- **Tags (5):** `serve`, `backhand`, `league`, `windy`, `nerves`.
- **Matches (8), dated relative to the day the seed runs:**
  - 6 played matches between 6 weeks and 3 days ago, each with a score,
    notes and one to three tags, on all four surfaces; the clay matches
    share a recurring problem in their notes (useful for the phase 8 RAG
    demo). At least one match has exactly two tags (for the phase 2 demo).
  - 2 planned matches without a score: one **tomorrow** (for the phase 6
    reminder demo) and one in 7 days.

## Decisions

- **The database enforces the data rules too**, not only Pydantic: trimmed
  non-empty names, lowercase emails and tag names, no empty-string score,
  and status consistent with score. Pydantic (phase 4) still validates first
  and gives readable 422s; the checks catch anything that bypasses it (the
  seed, `psql`, a bug).
- **Composite foreign keys for ownership:** `matches (opponent_id, user_id)
  → opponents (id, user_id)`, and the same for courts. The database itself
  guarantees that a match uses only its own user's opponent and court. This
  needs `uq_opponents_id_user_id` and `uq_courts_id_user_id`. Tag ownership
  in `match_tags` stays an API check (422 in phase 4), because the table
  keeps the two columns fixed in `tech-stack.md`.
- **Names unique ignoring case** for opponents and courts, through unique
  indexes on `(user_id, lower(name))`. The name is stored as typed.
- **`ON DELETE RESTRICT` stays as specified.** It was checked on PostgreSQL
  17: deleting an opponent with matches is refused, and deleting a user
  still cascades through opponents, courts and matches without error. A test
  covers both.
- **Status:** the application sets `status` with one helper,
  `match_status(score)` in `models.py` (`played` if there is a score,
  otherwise `planned`), and the check constraint guarantees it is never out
  of step. The seed uses the helper; phase 4 will too.
- **`updated_at`** is set by SQLAlchemy (`onupdate=func.now()`), not by a
  database trigger. Phase 4 must touch it when only a match's tags change.
- **Indexes on `user_id`:** for opponents, courts and tags, the unique
  `(user_id, …)` indexes already start with `user_id`, so no extra index is
  added. For matches, `(user_id, match_date)` serves the list query.
- **Constraint names** come from a naming convention on `Base.metadata`
  (`pk_%(table_name)s`, `fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s`,
  `uq_%(table_name)s_%(column_0_N_name)s`, `ck_%(table_name)s_%(constraint_name)s`,
  `ix_%(table_name)s_%(column_0_N_name)s`), so migrations and tests can
  refer to them by name.
- **One migration**, generated with `alembic revision --autogenerate` and
  then reviewed by hand. A test checks that the models and the migration
  agree (Alembic's `compare_metadata` reports no differences). Alembic does
  not compare check constraints, so `tests/test_schema.py` checks each of
  them by name.
- **Tests create tables with Alembic, not `create_all`**, so every test run
  also exercises the migration. The phase 1 migration test now runs
  `downgrade base` and then `upgrade head`, so it leaves the schema in
  place for the other tests.
- **Seed dates use the machine's local date.** `APP_TIMEZONE` arrives in
  phase 6.
- **Seed demo credentials** also become the example values in
  `mcp_server/.env.example` in `tech-stack.md`, so phase 7 works with the
  seeded user out of the box.
- **`tech-stack.md` is updated** with the extra checks, the composite
  foreign keys, the case-insensitive names, the indexes and the demo user.
