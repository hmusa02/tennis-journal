# Phase 7: MCP server — requirements

Branch: `phase-07-mcp` · Started: 29 Dec 2026 · Target: 30 Dec 2026

## Goal

An AI assistant, such as Claude Code, can read the player's journal and log a
match for them.

## Scope

1. **An MCP server** in `mcp_server/`, built with the official MCP Python SDK,
   over stdio.
2. **Four tools**: `list_matches`, `list_opponents`, `list_courts` (read) and
   `add_match` (write), see [Tools](#tools).
3. **A small API client** that logs in as one user and calls our REST API, see
   [API client](#api-client).
4. **Clear failures**: every one is raised as `ToolError`, see
   [Errors](#errors).
5. **Tests** with the SDK's in-memory client, and a new CI job.
6. **A README section** on connecting the server to Claude Code.

## Out of scope

- Adding opponents, courts or tags, and editing or deleting matches. The
  player does that in the app.
- MCP resources and prompts, and any transport other than stdio.
- More than one user per server, and any login other than email and password.
- Calling the deployed API. Phase 9 changes `TJ_API_URL` and tries it.
- Any change to the backend, the database or the frontend.

## Tools

The descriptions are what an agent reads to choose a tool, so each one says
what the tool returns and when to use it.

| Tool             | Input                                                                  | Returns |
|------------------|------------------------------------------------------------------------|---------|
| `list_matches`   | `status?` (`planned` or `played`), `limit?` (1 to 100, default 20)     | `{total, matches}` |
| `list_opponents` | nothing                                                                | a list of `{id, name}` |
| `list_courts`    | nothing                                                                | a list of `{id, name, surface}` |
| `add_match`      | `opponent`, `court`, `match_date`, `score?`, `notes?`, `tags?` (names) | the saved match |

A match is `{id, match_date, status, opponent, court, surface, score, notes,
tags}`, with names instead of nested objects.

**`list_matches`** returns the newest first. `total` counts all matches with
that status, so the agent can tell when it does not see all of them. The API
has no filter, so the server filters and cuts the list itself.

**`add_match`**

- `opponent`, `court` and `tags` are names. The server looks up the ids and
  ignores letter case and spaces around the name.
- A name must match completely. For an unknown one, nothing is saved and the
  error lists the names that exist.
- `match_date` is `YYYY-MM-DD`. The agent turns "tomorrow" into a date.
- There is no `status` input. The API derives it from the score, and the
  description says so: without a score the match is planned.
- The API checks the score format, the length of the notes and everything
  else. The server does not repeat those rules.

The read tools are marked with `readOnlyHint`, and `add_match` as a write that
deletes nothing and is not safe to repeat.

## API client

- **Settings** come from environment variables, or from `mcp_server/.env`,
  which git ignores. Real environment variables win.

  | Variable      | Example in `.env.example`   |
  |---------------|-----------------------------|
  | `TJ_API_URL`  | `http://localhost:8000/api` |
  | `TJ_EMAIL`    | `demo@example.com`          |
  | `TJ_PASSWORD` | `tennis-demo`               |

  All three are required. If one is missing, the server does not start; it
  names the variable and never shows a value.
- `TJ_API_URL` is the only place that holds the address. A `/` at the end
  does not matter.
- It logs in on the first call, not at startup, so a sleeping API cannot
  delay the start. The token stays in memory.
- After a 401 it logs in once more and repeats the request once.
- The timeout is 120 seconds, because the deployed API may be asleep.
- It uses only the normal endpoints with the player's own token, so the API's
  ownership rules hold unchanged. The server has no database access.

## Errors

Every failure we expect is raised as `ToolError`. The client then gets
`isError: true` and the message. No tool returns an error as a normal result.

| Failure                         | The message says                                    |
|---------------------------------|-----------------------------------------------------|
| wrong email or password         | login failed, check `TJ_EMAIL` and `TJ_PASSWORD`    |
| the API cannot be reached       | the address, and that the API may not be running    |
| no answer in 120 seconds        | the API may be waking up, try again                 |
| unknown opponent, court or tag  | the name, the existing names, and to add new ones in the app |
| 422 from the API                | each field with the API's own message               |
| any other error status          | the status and the API's `detail`                   |
| an answer that is not JSON      | unexpected answer, check `TJ_API_URL`               |

- **An unclear write is never repeated.** If the connection breaks after
  `add_match` was sent, or the API answers with a 5xx, the match may already be
  saved. The message says so and asks to check `list_matches` first.
- Messages and logs never contain the password or the token.
- Logs go to stderr, because stdout carries the MCP messages.

## Decisions

Chosen by the user:

- **`add_match` takes names, not ids.** The agent needs one call, and a wrong
  number cannot log the match against the wrong player. Names are unique per
  user, ignoring case, so a name never fits two rows.
- **An unknown name is an error.** A typo never creates a new opponent, and
  the phase keeps the four tools of the roadmap.
- **The login lives in `mcp_server/.env`**, read with `pydantic-settings` as
  in the backend. The password is never part of a command, the shell history
  or Claude Code's own config.

Checked on 29 Dec 2026 in a throwaway environment:

- **SDK version `mcp` 2.4.1**, the newest. In version 2 `FastMCP` is called
  `MCPServer`, and `Client(server)` is the in-memory client.
- **Only the text of a `ToolError` reaches the agent.** For any other
  exception it sees only "Error executing tool …", so the errors in the table
  above must all be converted.
- **Invalid arguments are already an error result.** The SDK checks them
  against the types, for example a `match_date` of "tomorrow".
- **`httpx2` instead of `httpx`.** SDK 2 already installs and uses it, so our
  client needs no second HTTP library. It has the same `MockTransport`.
- **No extra library for async tests.** `anyio`, which the SDK installs, has a
  pytest plugin.
- **Claude Code** (from its documentation): a stdio server has 30 seconds to
  start and no short limit per call. A call longer than 2 minutes moves to the
  background. Results over 25,000 tokens go to a file; 20 matches with the
  longest notes stay well below that.

Other decisions:

- **Notes are part of `list_matches`.** They are the player's own, and "what
  did I write about clay?" needs them. The AI assistant therefore sees them.
- **No `.mcp.json` in the repo.** It would offer everyone who opens the repo a
  server that cannot start without their own `.env`.
- **Accepted:** two parallel first calls may log in twice, which does no harm.
- **`tech-stack.md` and `roadmap.md` are updated** with these decisions.
