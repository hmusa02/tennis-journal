# Phase 6: Automation (n8n) — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run (28 and 29 Dec 2026).

The workflow and the n8n steps of the README were run in the editor of a
throwaway n8n 3.7.4, with a temporary database and backend and a fake SMTP
server. The Docker checks used a copy of `n8n_data`; the real volume was only
read. The user checked CI and ran the demo with a real email. Those four boxes
were ticked after the merge, on the phase 7 branch.

## Spec and constitution

- [x] The user approved this spec before any application code was written.
- [x] `requirements.md`, `plan.md` and `validation.md` match what was built.
- [x] `tech-stack.md`, `roadmap.md` and `CLAUDE.md` reflect the phase's
      decisions.
- [x] Every task group in `plan.md` is one commit on the branch.
- [x] No frontend file, migration or new library is part of the branch.

## Endpoint (automated tests)

- [x] 401 without a key, with a wrong key, with a user's bearer token, and
      always when the server has no key.
- [x] Only tomorrow's planned matches are returned: no played ones, no other
      days.
- [x] The matches of several users are returned, each with the right email,
      and without notes, tags or ids.
- [x] No matches tomorrow returns 200 and `[]`.
- [x] "Tomorrow" is right around midnight in `APP_TIMEZONE`.
- [x] A short key or an unknown timezone stops the app at startup, and the
      error does not show the key.

## Docker

- [x] `docker compose up -d` starts only the database, also on a computer
      without the `n8n_data` volume.
- [x] `docker compose --profile n8n up -d` starts n8n with the existing SMTP
      credential.
- [x] `n8n_data` is external in `docker-compose.yml`, so `down -v` cannot
      delete it. (Checked with a test volume, never with the real one.)
- [x] The development data is unchanged on `postgres:17`.
- [x] n8n is reachable only from the Mac itself.

## Workflow (throwaway n8n, fake SMTP server)

- [x] The committed file imports without errors.
- [x] Two matches send two emails, each to the right player with the right
      opponent, court, surface and date.
- [x] No matches tomorrow: the run succeeds and sends nothing.
- [x] A wrong API key: the run fails and sends nothing.
- [x] One refused recipient does not stop the other email.
- [x] Changing `api_url` in the Settings node is enough to call another
      address.

## Secrets

- [x] The export has no key, password, personal email address or instance
      details (automated test).
- [x] No `.env` file is tracked by git, and the real key and SMTP password
      are nowhere in the branch's commits.

## Tests and CI

- [x] `pytest` passes locally on `postgres:17`.
- [x] `npm test` and `npm run build` still pass locally.
- [x] CI is green on the phase 6 pull request.

## README

- [x] It explains how to import, set up, run and publish the workflow, and how
      to change the API URL.
- [x] The README steps work as written.

## Demo (by the user)

- [x] With an account that has a real email address, create a planned match
      for tomorrow, run the workflow by hand in n8n and receive the email.
- [x] Delete the match, run the workflow again and receive nothing.
- [x] The workflow is published, and the 18:00 run shows up in n8n's
      executions.
