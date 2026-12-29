# Phase 7: MCP server — plan

Each task group ends in exactly one local commit. Nothing is pushed by
Claude; the user pushes and opens the pull request. Groups 1 to 3 start only
after the user approves this spec.

The branch also has one commit before the spec: the last checks of phase 6,
done by the user, are ticked in its `validation.md`.

## 0. Phase spec

- Write `requirements.md`, `plan.md` and `validation.md` in this folder.
- Update `tech-stack.md` (MCP server, layout, tests) and phase 7 in
  `roadmap.md`.

Commit: `Add phase 7 MCP server spec`

## 1. API client and CI

- `mcp_server/requirements.txt` with exact versions: `mcp`, `httpx2`,
  `pydantic-settings`, `pytest`.
- `mcp_server/config.py`: the three settings, from the environment or from the
  `.env` next to the file, whatever the working directory is.
- `mcp_server/api_client.py`: log in, send a request, log in again after a
  401, and turn every failure into a `ToolError`.
- `mcp_server/.env.example` with the demo user.
- `ci.yml`: a job `mcp-server` on Python 3.12 that runs `pytest`. It needs no
  database and no secret.
- Tests (`tests/test_config.py`, `tests/test_api_client.py`), with
  `MockTransport` instead of the API:
  - settings: from a file, the environment wins, a missing variable and a bad
    URL are refused without showing a value
  - the first request logs in and sends the token; the second one reuses it
  - 401: one new login and one repeat; a second 401 is an error; a wrong
    password is an error without a repeat
  - every row of the error table, also for the login request itself
  - a POST that times out, breaks or gets a 5xx is sent once and says that it
    may have been saved; one that never connected does not say so
  - no message contains the password or the token
  - the timeout is 120 seconds; a URL with and without `/` at the end works

Commit: `Add the API client of the MCP server`

## 2. Tools

- `mcp_server/server.py`: `create_server(api)` with the four tools, their
  descriptions and hints, and a `main` that reads the settings and runs over
  stdio.
- Tests (`tests/test_tools.py`), through the SDK's in-memory client:
  - exactly four tools, each with a description, a description for every
    input, and the right hints
  - `list_matches`: the fields, both statuses, the default and other limits,
    `total`, an empty journal, limits 0 and 101 refused
  - `list_opponents` and `list_courts`: the fields, and an empty list
  - `add_match`: the exact request body with and without the optional inputs;
    names in another letter case and with spaces, also `Đ` and `č`; the saved
    match is returned
  - an unknown opponent, court or tag is an error with the existing names, and
    no POST is sent; also when the player has no opponents at all
  - a 422, a wrong password, an API that is down and a bad date all come back
    with `is_error`
- Test (`tests/test_stdio.py`): the real process starts over stdio from another
  folder and lists its tools; without settings it stops, names the missing
  variable on stderr and prints nothing on stdout.

Commit: `Add the MCP server with four tools`

## 3. README and checks

- README: create the virtual environment and `.env`, connect the server with
  `claude mcp add`, check it with `/mcp`, example questions, use it from other
  folders, change the API URL, remove it, and what the usual errors mean. Also
  the project description, tests and CI sections.
- Check against the real backend with a temporary database and two users: all
  four tools over stdio, the match shows up in the API, the other user's
  opponent is unknown, and a restart with another JWT secret leads to a new
  login.
- `CLAUDE.md`: current state, commands and the architecture notes.
- Tick `validation.md` and mark phase 7 as done in `roadmap.md`.
- The user connects Claude Code and runs the demo.

Commit: `Document the MCP server and mark phase 7 as done`
