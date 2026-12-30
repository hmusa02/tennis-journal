# Phase 8: RAG (ask your journal) — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run (30 Dec 2026).

The browser check used headless Chrome, a temporary database with two users and
a local stand-in for the Claude API. The user then checked the live demo in the
app. The README steps were walked through with a temporary database and the real
key, including a wrong key and an empty one. Still open: CI on the pull request,
which is ticked at the start of phase 9.

## Spec and constitution

- [x] The user approved this spec before any application code was written.
- [x] `requirements.md`, `plan.md` and `validation.md` match what was built.
- [x] `mission.md`, `tech-stack.md`, `roadmap.md` and `CLAUDE.md` reflect the
      phase's decisions.
- [x] Every task group in `plan.md` is one commit on the branch.
- [x] There are still six tables, and `anthropic` is the only new library.

## Search (automated tests)

- [x] It finds words in the notes, opponent, court, surface and tags, and other
      forms of a word.
- [x] It finds matches by their result (won or lost).
- [x] One shared word is enough, the best match comes first, and there are at
      most 5.
- [x] Special characters in a question cause no error.

## Privacy (automated tests)

- [x] The search never returns another user's matches.
- [x] With two users, neither the request to Claude nor the sources contain
      anything of the other user.
- [x] The request to Claude contains no email.

## Answer and errors (automated tests)

- [x] The sources are exactly the matches that were sent to Claude.
- [x] The instructions for Claude forbid presenting a count as complete.
- [x] The instructions for Claude ask for plain text, and forbid merging details
      from different matches into one claim.
- [x] The page shows no stray `**`.
- [x] Nothing found gives a clear answer without a call to Claude.
- [x] Every failure of the API gives 502 with a clear message.
- [x] Without a key, `/api/ask` gives 503, and the app starts and everything
      else works.
- [x] 401 without a token, 422 for a bad question.

## Limits (automated tests)

- [x] A question over 500 characters is refused.
- [x] After the daily limit the API gives 429 and does not call Claude.
- [x] The limit is per user, starts again the next day and holds for parallel
      requests.
- [x] The migration goes up and down and keeps existing users.

## Ask page

- [x] Tests cover loading, answer, nothing found and error.
- [x] Each source links to its match, and the answer is still there after going
      back.
- [x] After a logout, the next user sees no old question or answer.
- [x] Checked in a browser at 360px and on a desktop.

## Secrets

- [x] `backend/.env` is ignored by git, and `ANTHROPIC_API_KEY` in
      `.env.example` is empty.
- [x] No key is in the branch's commits, in the logs or in an API answer.

## Tests and CI

- [x] `pytest` passes locally with no key and with a dummy key, without any
      call to the real API.
- [x] The frontend and MCP tests pass locally, and the frontend builds.
- [ ] CI is green on the phase 8 pull request, without an Anthropic secret in
      GitHub.

## README

- [x] It explains the key, the cost cap, the daily limit and what is sent to
      Anthropic.
- [x] The README steps work as written.

## Demo (with a real key)

- [x] The cost is capped in the Anthropic Console: 5 dollars of prepaid credit,
      auto-reload off.
- [x] As the demo user, "What do I struggle with on clay?" gives an answer
      about the clay matches, and the links open them.
- [x] The same answer has no Markdown, and says about each match only what its
      own record says.
- [x] "How many times did I beat Ana?" says that the answer covers only the
      matches shown.
- [x] "What is the capital of France?" says that nothing was found.
- [x] With an empty key, the Ask page shows a clear error and the match list
      still works.
