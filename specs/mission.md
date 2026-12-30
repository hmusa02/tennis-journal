# Mission

## Why Tennis Journal exists

Amateur tennis players play a lot of matches and remember few of them. Who
did I play last month? What was the score? Why did I lose on clay again?
Notes end up scattered across chat messages, phone notes or nowhere at all.

**Tennis Journal gives recreational and club players one simple, private
place to log their matches: who they played, where, when, the score, and
what they learned. They can then ask questions about their own notes.**

## Who it is for

- Recreational and club-level players who play regularly (league, friends,
  local tournaments).
- They use it on their phone, usually right before or right after a match.
- They are not coaches or analysts. They want a journal, not a stats
  platform.

## What it does

1. A player registers, logs in and logs out with email and password.
2. A player keeps their own lists of **opponents**, **courts** (name and
   surface) and **tags** (for example `serve`, `league`, `windy`).
3. A player adds a match: opponent, court, date, score (optional), notes
   (optional) and any number of tags. They can list, edit and delete their
   matches.
4. A player only ever sees their own data: matches, opponents, courts, tags
   and answers.
5. The day before a planned match, the player gets a **reminder email**,
   sent by an n8n automation that runs on the developer's Mac.
6. A player can **ask questions about their journal**, like "What do I
   struggle with on clay?". The answer is generated from their own matches and
   notes only and shows the matches it used as sources (RAG).
7. An AI assistant can read and log matches for the player through an **MCP
   server**.
8. The app runs at a **public URL** on Render's free tier, set up with
   Terraform and redeployed on every merge to `main`.

### Core rule: match status

- A new match is **planned** by default.
- It becomes **played** as soon as it has a score.
- The server sets the status from the score. The user never sets it by hand.
  Removing the score turns the match back into planned.

## Principles

- **Simple over clever.** This is a small student project with a fixed
  scope: six tables (see [tech-stack.md](tech-stack.md)) and the ten phases
  in [roadmap.md](roadmap.md). Each phase is built in the simplest way that
  meets its requirement. Anything beyond that waits.
- **Private by default.** Every match, opponent, court and tag belongs to
  exactly one user. No sharing, no public profiles.
- **Mobile-first.** Every screen must work well on a phone before it is
  polished for desktop.
- **Always demoable.** Every roadmap phase ends with something that can be
  shown working in the browser, through the API or in the deployed app.
- **Honest feedback.** The UI always shows loading, error and empty states.
  The API returns meaningful HTTP status codes and clear JSON errors.
- **Tested.** Every phase ships with automated tests, and CI runs them on
  every pull request.

## Non-goals

- No roles, admins, teams, clubs or coach accounts.
- No sharing matches or following other players.
- No live scoring, rankings, statistics dashboards or charts.
- No social login, password reset, email verification or refresh tokens.
- No shared opponent, court or tag lists between users.
- No always-on hosting. On the free tier the API sleeps after 15 minutes
  without traffic and takes about a minute to wake up, and the database
  expires 30 days after it was created. Both are accepted.

## Success criteria

By **10 January 2027** the app is fully working, tested and deployed:

- A new user can register, log in and save their first match in under a
  minute on a phone, at the public URL, once the API is awake.
- A user can never read, change or delete another user's data, and the RAG
  answers never use another user's notes. Tests cover this.
- A planned match for tomorrow in the deployed app triggers a reminder email
  from n8n on the developer's Mac, even if the API was asleep.
- The "ask" feature works in the deployed app and shows its sources.
- An MCP client can list and add matches through the MCP server.
- Every merge to `main` deploys automatically and then passes the health
  check.
- Anyone can clone the repo and run it, run the tests and connect the MCP
  server by following the README.
