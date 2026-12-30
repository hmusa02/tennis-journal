# Phase 8: RAG (ask your journal) — plan

Each task group ends in exactly one local commit. Nothing is pushed by
Claude; the user pushes and opens the pull request. Groups 1 to 6 start only
after the user approves this spec.

The branch has two more commits. Before the spec: the last checks of phase 7,
done by the user, are ticked in its `validation.md`. It was missing from
`main` and is cherry-picked. After the spec: the two additions the user made
when approving it (no complete counts, and the result in the search).

## 0. Phase spec

- Write `requirements.md`, `plan.md` and `validation.md` in this folder.
- Update RAG, data model, API, settings, layout and tests in `tech-stack.md`,
  phase 8 in `roadmap.md`, and the ask feature in `mission.md`.

Commit: `Add phase 8 ask journal spec`

## 1. Search

- `app/models.py`: `match_result(score)` next to `match_status`.
- `app/services/ask.py`: `find_matches(db, user_id, question)`.
- Tests (`tests/test_ask_search.py`):
  - a word in the notes, opponent, court, surface or a tag finds the match,
    also in another form ("struggle" finds "struggled")
  - "won", "win", "lost" and "lose" find matches with that result; planned
    matches and equal sets have none
  - one shared word is enough; more shared words rank higher; equal ranks are
    newest first; at most 5 results
  - matches without notes, without tags and planned ones are found
  - **another user's matches are never returned**, even if only they fit
  - no shared word, only stop words, and an empty journal find nothing
  - quotes, operators and other special characters cause no error

Commit: `Add the full-text search over the journal`

## 2. Claude client

- `requirements.txt`: `anthropic==2.25.0`.
- `config.py` and `.env.example`: `ANTHROPIC_API_KEY` (empty) and
  `ANTHROPIC_MODEL`.
- `app/claude.py`: builds the prompt, calls the SDK, returns the text or raises
  one error for every failure. The dependency gives `None` without a key.
- `conftest.py`: the key is emptied for every test, so without a fake there is
  no function that could call Claude.
- Tests (`tests/test_claude.py`, `tests/test_config.py`), with `MockTransport`:
  - the request has the model, the effort, the token limit, the question, the
    date and every field of the matches, and no email
  - **the instructions say that only some matches are shown, and that a count is
    never complete**
  - the text is found behind a `thinking` block
  - 400, 401, 429, 500, a timeout, no connection, a refusal, a cut-off answer
    and an answer without text all raise the same error
  - neither the error nor the log contains the key, the question or notes
  - the settings load without a key, and the key is hidden when printed

Commit: `Add the Claude client for answers`

## 3. Daily limit

- Migration and model: `users.ask_date` and `users.ask_count`. The test that
  allowed exactly one migration now checks that there is one line of them.
- `config.py` and `.env.example`: `ASK_DAILY_LIMIT` (default 20, at least 1).
- `app/services/ask.py`: count one question or refuse it.
- Tests (`tests/test_ask_limit.py`, `tests/test_schema.py`):
  - the last allowed question passes and the next one is refused
  - a new day starts at zero, by the date in `APP_TIMEZONE`
  - each user has their own count
  - parallel requests cannot pass the limit
  - the migration goes up and down and keeps existing users

Commit: `Limit the questions per user and day`

## 4. Endpoint

- Schemas, `answer_question` in `app/services/ask.py`, `app/routers/ask.py`,
  and the handlers for 429, 502 and 503 in `main.py`.
- Tests (`tests/test_ask.py`):
  - 200 with the answer, and the sources are exactly the matches sent to Claude
  - **with two users, neither the call to Claude nor the sources contain
    anything of the other user**
  - nothing found: a clear answer, no sources, no call, nothing counted, also
    without a key
  - 401 without a token; 422 for a missing, blank, too short or too long
    question; 500 characters pass
  - 429 after the limit, without a call; 502 when Claude fails, and it counts;
    503 without a key, and it does not count
  - without a key, the matches still work

Commit: `Add the ask endpoint`

## 5. Ask page

- `ask` in `api.js`, `stores/askStore.js`, `pages/AskPage.jsx`, the route, the
  nav link with an icon, and the styles.
- Tests (`askStore.test.js`, `AskPage.test.jsx`, `App.test.jsx`):
  - loading, answer with links to the matches, nothing found, and the errors
    422, 429, 502 and 503 with the server's message
  - the question stays in the box after an error; no second request while one
    is loading; a blank question is not sent
  - the answer is shown as text, not as HTML
  - another token empties the store and drops a late answer
  - `/ask` needs a login, and the nav link is marked as current
- Check by hand in a browser at 360px and on a desktop: all states, five tabs
  without overflow, a long answer.

Commit: `Add the Ask page`

## 6. README and checks

- README: get a key and put it into `backend/.env`, set the spend limit in the
  Anthropic Console, the daily limit, what is sent to Anthropic, the error
  messages, and that tests need no key. Also the project description.
- Check against the running app with a temporary database, two users and a
  local fake of the Claude API: the whole flow, every error, and the rest of
  the app without a key.
- Run all tests with `ANTHROPIC_API_KEY` unset and with a dummy value.
- `CLAUDE.md`: current state, services errors and the architecture notes.
- Tick `validation.md` and mark phase 8 as done in `roadmap.md`.
- The user adds the key and runs the demo.

Commit: `Document the ask feature and mark phase 8 as done`

## 7. Fixes after the live demo

- `app/claude.py`: ask for plain text, and keep the details of different matches
  apart.
- `AskPage.jsx`: show no stray `**`.
- Tests: both rules are in the instructions; the page hides `**` and keeps
  lines and single asterisks.

Commit: `Keep answers in plain text and claims with their match`

## 8. Final checks

- Walk through README section 6 with a temporary database and the real key, and
  fix what does not match: how the cost is capped, and the status codes.
- Tick what is confirmed in `validation.md`. Only CI stays open; it is ticked at
  the start of phase 9.

Commit: `Confirm the phase 8 checks and correct the README`
