# Phase 8: RAG (ask your journal) — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run.

## Spec and constitution

- [x] The user approved this spec before any application code was written.
- [ ] `requirements.md`, `plan.md` and `validation.md` match what was built.
- [ ] `mission.md`, `tech-stack.md`, `roadmap.md` and `CLAUDE.md` reflect the
      phase's decisions.
- [ ] Every task group in `plan.md` is one commit on the branch.
- [ ] There are still six tables, and `anthropic` is the only new library.

## Search (automated tests)

- [ ] It finds words in the notes, opponent, court, surface and tags, and other
      forms of a word.
- [ ] It finds matches by their result (won or lost).
- [ ] One shared word is enough, the best match comes first, and there are at
      most 5.
- [ ] Special characters in a question cause no error.

## Privacy (automated tests)

- [ ] The search never returns another user's matches.
- [ ] With two users, neither the request to Claude nor the sources contain
      anything of the other user.
- [ ] The request to Claude contains no email.

## Answer and errors (automated tests)

- [ ] The sources are exactly the matches that were sent to Claude.
- [ ] The instructions for Claude forbid presenting a count as complete.
- [ ] Nothing found gives a clear answer without a call to Claude.
- [ ] Every failure of the API gives 502 with a clear message.
- [ ] Without a key, `/api/ask` gives 503, and the app starts and everything
      else works.
- [ ] 401 without a token, 422 for a bad question.

## Limits (automated tests)

- [ ] A question over 500 characters is refused.
- [ ] After the daily limit the API gives 429 and does not call Claude.
- [ ] The limit is per user, starts again the next day and holds for parallel
      requests.
- [ ] The migration goes up and down and keeps existing users.

## Ask page

- [ ] Tests cover loading, answer, nothing found and error.
- [ ] Each source links to its match, and the answer is still there after going
      back.
- [ ] After a logout, the next user sees no old question or answer.
- [ ] Checked in a browser at 360px and on a desktop.

## Secrets

- [ ] `backend/.env` is ignored by git, and `ANTHROPIC_API_KEY` in
      `.env.example` is empty.
- [ ] No key is in the branch's commits, in the logs or in an API answer.

## Tests and CI

- [ ] `pytest` passes locally with no key and with a dummy key, without any
      call to the real API.
- [ ] The frontend and MCP tests pass locally, and the frontend builds.
- [ ] CI is green on the phase 8 pull request, without an Anthropic secret in
      GitHub.

## README

- [ ] It explains the key, the spend limit, the daily limit and what is sent to
      Anthropic.
- [ ] The README steps work as written.

## Demo (by the user, with a real key)

- [ ] A monthly spend limit is set in the Anthropic Console.
- [ ] As the demo user, "What do I struggle with on clay?" gives an answer
      about the clay matches, and the links open them.
- [ ] "How many times did I beat Ana?" says that the answer covers only the
      matches shown.
- [ ] "What is the capital of France?" says that nothing was found.
- [ ] With an empty key, the Ask page shows a clear error and the match list
      still works.
