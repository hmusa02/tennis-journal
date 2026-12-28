# Phase 6: Automation (n8n) — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run.

## Spec and constitution

- [ ] The user approved this spec before any application code was written.
- [ ] `requirements.md`, `plan.md` and `validation.md` match what was built.
- [ ] `tech-stack.md`, `roadmap.md` and `CLAUDE.md` reflect the phase's
      decisions.
- [ ] Every task group in `plan.md` is one commit on the branch.
- [ ] No frontend file, migration or new library is part of the branch.

## Endpoint (automated tests)

- [ ] 401 without a key, with a wrong key, with a user's bearer token, and
      always when the server has no key.
- [ ] Only tomorrow's planned matches are returned: no played ones, no other
      days.
- [ ] The matches of several users are returned, each with the right email,
      and without notes, tags or ids.
- [ ] No matches tomorrow returns 200 and `[]`.
- [ ] "Tomorrow" is right around midnight in `APP_TIMEZONE`.
- [ ] A short key or an unknown timezone stops the app at startup, and the
      error does not show the key.

## Docker

- [ ] `docker compose up -d` starts only the database, also on a computer
      without the `n8n_data` volume.
- [ ] `docker compose --profile n8n up -d` starts n8n with the existing SMTP
      credential.
- [ ] `n8n_data` is external in `docker-compose.yml`, so `down -v` cannot
      delete it. (Checked with a test volume, never with the real one.)
- [ ] The development data is unchanged on `postgres:17`.
- [ ] n8n is reachable only from the Mac itself.

## Workflow (throwaway n8n, fake SMTP server)

- [ ] The committed file imports without errors.
- [ ] Two matches send two emails, each to the right player with the right
      opponent, court, surface and date.
- [ ] No matches tomorrow: the run succeeds and sends nothing.
- [ ] A wrong API key: the run fails and sends nothing.
- [ ] One refused recipient does not stop the other email.
- [ ] Changing `api_url` in the Settings node is enough to call another
      address.

## Secrets

- [ ] The export has no key, password, personal email address or instance
      details (automated test).
- [ ] No `.env` file is tracked by git, and the real key and SMTP password
      are nowhere in the branch's commits.

## Tests and CI

- [ ] `pytest` passes locally on `postgres:17`.
- [ ] `npm test` and `npm run build` still pass locally.
- [ ] CI is green on the phase 6 pull request.

## README

- [ ] It explains how to import, set up, run and publish the workflow, and how
      to change the API URL.
- [ ] The README steps work as written.

## Demo (by the user)

- [ ] With an account that has a real email address, create a planned match
      for tomorrow, run the workflow by hand in n8n and receive the email.
- [ ] Delete the match, run the workflow again and receive nothing.
- [ ] The workflow is published, and the 18:00 run shows up in n8n's
      executions.
