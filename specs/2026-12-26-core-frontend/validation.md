# Phase 5: Core frontend — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run (26 Dec 2026). The browser checks were
run in headless Chrome at 360px and 1280px, against the real backend on a
freshly migrated and seeded temporary database.
The design approval and the green CI run on the pull request were confirmed by
the user.

## Spec and constitution

- [x] The user approved this spec before any application code was written.
- [x] `requirements.md`, `plan.md` and `validation.md` match what was built.
- [x] `tech-stack.md`, `roadmap.md` and `CLAUDE.md` reflect the phase.
- [x] Every task group in `plan.md` is one commit on the branch.
- [x] No backend file and no new library is part of the branch.

## Opponents, courts and tags

- [x] Each can be listed, added, edited and deleted in the browser.
- [x] A taken name shows the server's message, and the typed text stays.
- [x] Deleting asks first, and "Cancel" deletes nothing.
- [x] Deleting an opponent or court that has matches shows "This opponent
      (or court) has matches and cannot be deleted" in its row, and the row
      stays.

## Matches

- [x] The list shows date, status, opponent, score, court, surface and tags,
      newest first.
- [x] A match with notes shows a preview of at most two lines, cut off with
      an ellipsis; a match without notes shows none.
- [x] A match can be added with an opponent and court from the lists and
      several tags.
- [x] A new user can add a first match without leaving the match form.
- [x] Adding a score turns a match into played, and clearing it turns it back
      into planned.
- [x] Editing one field keeps the others, including notes and tags.
- [x] Deleting asks first and then returns to the list.
- [x] An unknown match id shows "Match not found".

## States and safety

- [x] Every page shows loading, empty and error states, and "Try again"
      recovers after the backend was stopped.
- [x] Validation messages appear under the right field.
- [x] A double tap on "Save" saves once.
- [x] After a logout and a login as another user, nothing of the first user
      is shown.
- [x] `fetch` is called only in `services/api.js`.

## Design

- [x] Every page, including login, works at 360px and 1280px without
      horizontal scrolling, also with 100-character names.
- [x] Touch targets are at least 44px at 360px.
- [x] The tab bar is at the bottom at 360px and never covers content; at
      1280px the links are in the top bar.
- [x] The whole match flow works with the keyboard only, with a visible
      focus.
- [x] The user looked at the design on a phone-width and a desktop screen and
      accepted it.

**Still to do in phase 9:** check the bottom tab bar and the date field on a
real iPhone, once there is a public URL. It does not block this phase.

## Tests and CI

- [x] `npm test` and `npm run build` pass locally.
- [x] `pytest` still passes locally.
- [x] CI is green on the phase 5 pull request.

## README

- [x] The README describes what the app can do now, and its steps work as
      written.

## Demo

- [x] At phone width: add an opponent, a court and a tag, log a planned
      match, edit it to add a score, and delete it.
