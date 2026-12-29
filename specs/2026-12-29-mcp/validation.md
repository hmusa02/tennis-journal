# Phase 7: MCP server — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run.

## Spec and constitution

- [ ] The user approved this spec before any application code was written.
- [ ] `requirements.md`, `plan.md` and `validation.md` match what was built.
- [ ] `tech-stack.md`, `roadmap.md` and `CLAUDE.md` reflect the phase's
      decisions.
- [ ] Every task group in `plan.md` is one commit on the branch.
- [ ] No backend, frontend or migration file is part of the branch.

## Tools (automated tests, in-memory client)

- [ ] The server has exactly the four tools, at least one of them a write.
- [ ] Every tool and every input has a description, and the read tools are
      marked as read-only.
- [ ] `list_matches` filters by status, respects the limit and reports the
      total.
- [ ] `add_match` finds names in any letter case and sends the right ids.
- [ ] An unknown name saves nothing and lists the existing names.

## Errors (automated tests)

- [ ] Every failure in the error table reaches the client with `is_error`,
      never as a normal result.
- [ ] A write whose outcome is unclear is not repeated, and the message says
      that it may have been saved.
- [ ] No message contains the password or the token.

## API client (automated tests)

- [ ] It logs in on the first call, reuses the token and logs in again after
      a 401.
- [ ] The timeout is 120 seconds.
- [ ] A missing setting stops the server and names the variable, without
      showing a value.

## Against the real backend (stdio, temporary database)

- [ ] All four tools work, and the added match is in the API with the right
      status.
- [ ] One user's server never shows or uses another user's data.
- [ ] After the token becomes invalid, the next call still works.
- [ ] With the backend stopped, the tool reports an error.
- [ ] Changing `TJ_API_URL` alone is enough to call another address.

## Secrets

- [ ] `mcp_server/.env` is ignored by git, and `.env.example` holds only the
      public demo login.
- [ ] No real password or token is in the branch's commits.

## Tests and CI

- [ ] `pytest` passes locally in `mcp_server/`.
- [ ] The backend and frontend tests still pass locally.
- [ ] CI is green on the phase 7 pull request, including the MCP job.

## README

- [ ] It explains how to install, configure, connect, check and remove the
      server in Claude Code.
- [ ] The README steps work as written.

## Demo (by the user)

- [ ] `/mcp` in Claude Code shows `tennis-journal` as connected with four
      tools.
- [ ] "Log a match against Ana tomorrow on the city clay court" adds a
      planned match that is visible in the app.
- [ ] "Log a match against Zoran tomorrow" explains that there is no such
      opponent, and nothing is saved.
