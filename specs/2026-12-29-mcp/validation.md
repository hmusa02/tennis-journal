# Phase 7: MCP server — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run (29 Dec 2026).

The checks against the real backend used a temporary database with two users.
The README commands were run with a temporary Claude Code configuration, and
Claude Code answered the README's example questions with that temporary
database. The user checked CI and ran the demo in Claude Code, with 5 January
2027 as the match date instead of "tomorrow".

## Spec and constitution

- [x] The user approved this spec before any application code was written.
- [x] `requirements.md`, `plan.md` and `validation.md` match what was built.
- [x] `tech-stack.md`, `roadmap.md` and `CLAUDE.md` reflect the phase's
      decisions.
- [x] Every task group in `plan.md` is one commit on the branch.
- [x] No backend, frontend or migration file is part of the branch.

## Tools (automated tests, in-memory client)

- [x] The server has exactly the four tools, at least one of them a write.
- [x] Every tool and every input has a description, and the read tools are
      marked as read-only.
- [x] `list_matches` filters by status, respects the limit and reports the
      total.
- [x] `add_match` finds names in any letter case and sends the right ids.
- [x] An unknown name saves nothing and lists the existing names.

## Errors (automated tests)

- [x] Every failure in the error table reaches the client with `is_error`,
      never as a normal result.
- [x] A write whose outcome is unclear is not repeated, and the message says
      that it may have been saved.
- [x] No message contains the password or the token.

## API client (automated tests)

- [x] It logs in on the first call, reuses the token and logs in again after
      a 401.
- [x] The timeout is 120 seconds.
- [x] A missing setting stops the server and names the variable, without
      showing a value.

## Against the real backend (stdio, temporary database)

- [x] All four tools work, and the added match is in the API with the right
      status.
- [x] One user's server never shows or uses another user's data.
- [x] After the token becomes invalid, the next call still works.
- [x] With the backend stopped, the tool reports an error.
- [x] Changing `TJ_API_URL` alone is enough to call another address.

## Secrets

- [x] `mcp_server/.env` is ignored by git, and `.env.example` holds only the
      public demo login.
- [x] No real password or token is in the branch's commits.

## Tests and CI

- [x] `pytest` passes locally in `mcp_server/`.
- [x] The backend and frontend tests still pass locally.
- [x] CI is green on the phase 7 pull request, including the MCP job.

## README

- [x] It explains how to install, configure, connect, check and remove the
      server in Claude Code.
- [x] The README steps work as written.

## Demo (by the user)

- [x] `/mcp` in Claude Code shows `tennis-journal` as connected with four
      tools.
- [x] "Log a match against Ana tomorrow on the city clay court" adds a
      planned match that is visible in the app.
- [x] "Log a match against Zoran tomorrow" explains that there is no such
      opponent, and nothing is saved.
