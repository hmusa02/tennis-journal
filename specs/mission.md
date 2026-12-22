# Mission

## Why Tennis Journal exists

Amateur tennis players play a lot of matches and remember few of them. Who
did I play last month? What was the score? Why did I lose on clay again?
Notes end up scattered across chat messages, phone notes or nowhere at all.

**Tennis Journal gives recreational and club players one simple, private
place to log their matches: who they played, when, on what surface, the
score, and what they learned.**

## Who it is for

- Recreational and club-level players who play regularly (league, friends,
  local tournaments).
- They use it on their phone, usually right before or right after a match.
- They are not coaches or analysts. They want a journal, not a stats
  platform.

## What it does (MVP)

1. A player registers and logs in with email and password.
2. A player adds a match: opponent, date, surface, score (optional) and
   notes (optional).
3. A player sees a list of their matches and can edit or delete any of them.
4. A player only ever sees their own matches.

### Core rule: match status

- A new match is **planned** by default.
- It becomes **played** as soon as it has a score.
- The server sets the status from the score. The user never sets it by hand.
  Removing the score turns the match back into planned.

## Principles

- **Simple over clever.** This is a small student project. Two tables
  (`users`, `matches`), three screens (login/register, match list,
  add/edit match). If a feature needs more, it waits.
- **Private by default.** Every match belongs to exactly one user. No
  sharing, no public profiles.
- **Mobile-first.** Every screen must work well on a phone before it is
  polished for desktop.
- **Always demoable.** Every roadmap phase ends with something that can be
  shown working in the browser or through the API.
- **Honest feedback.** The UI always shows loading and error states. The API
  returns meaningful HTTP status codes and clear JSON errors.

## Non-goals

- No roles, admins, teams, clubs or coach accounts.
- No sharing matches or following other players.
- No live scoring, rankings, statistics dashboards or charts.
- No social login, password reset or email verification in the MVP.

## Future vision (after the MVP)

These features build on the same two tables and come after the core app
works:

- **Match reminders.** An n8n automation reminds players about upcoming
  planned matches.
- **Ask about my game.** Match notes go to a RAG knowledge base, so a player
  can ask questions like "What do I struggle with on clay?" and get answers
  from their own notes only.
- **MCP tool.** The journal is exposed as an MCP tool, so an AI assistant can
  list and log matches for the player.
- **Cloud deploy.** Terraform describes the infrastructure and deploys it.

## Success criteria

- A new user can register, log in and save their first match in under a
  minute on a phone.
- A user can never read, change or delete another user's match. Tests cover
  this.
- Anyone can clone the repo and run backend, frontend and database by
  following the README and the sample `.env` files.
