# Phase 5: Core frontend — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run.

## Spec and constitution

- [ ] The user approved this spec before any application code was written.
- [ ] `requirements.md`, `plan.md` and `validation.md` match what was built.
- [ ] `tech-stack.md`, `roadmap.md` and `CLAUDE.md` reflect the phase.
- [ ] Every task group in `plan.md` is one commit on the branch.
- [ ] No backend file and no new library is part of the branch.

## Opponents, courts and tags

- [ ] Each can be listed, added, edited and deleted in the browser.
- [ ] A taken name shows the server's message, and the typed text stays.
- [ ] Deleting asks first, and "Cancel" deletes nothing.
- [ ] Deleting an opponent or court that has matches shows "This opponent
      (or court) has matches and cannot be deleted" in its row, and the row
      stays.

## Matches

- [ ] The list shows date, status, opponent, score, court, surface and tags,
      newest first.
- [ ] A match with notes shows a preview of at most two lines, cut off with
      an ellipsis; a match without notes shows none.
- [ ] A match can be added with an opponent and court from the lists and
      several tags.
- [ ] A new user can add a first match without leaving the match form.
- [ ] Adding a score turns a match into played, and clearing it turns it back
      into planned.
- [ ] Editing one field keeps the others, including notes and tags.
- [ ] Deleting asks first and then returns to the list.
- [ ] An unknown match id shows "Match not found".

## States and safety

- [ ] Every page shows loading, empty and error states, and "Try again"
      recovers after the backend was stopped.
- [ ] Validation messages appear under the right field.
- [ ] A double tap on "Save" saves once.
- [ ] After a logout and a login as another user, nothing of the first user
      is shown.
- [ ] `fetch` is called only in `services/api.js`.

## Design

- [ ] Every page, including login, works at 360px and 1280px without
      horizontal scrolling, also with 100-character names.
- [ ] Touch targets are at least 44px at 360px.
- [ ] The tab bar is at the bottom at 360px and never covers content; at
      1280px the links are in the top bar.
- [ ] The whole match flow works with the keyboard only, with a visible
      focus.
- [ ] The user looked at the design on a phone-width and a desktop screen and
      accepted it.

## Tests and CI

- [ ] `npm test` and `npm run build` pass locally.
- [ ] `pytest` still passes locally.
- [ ] CI is green on the phase 5 pull request.

## README

- [ ] The README describes what the app can do now, and its steps work as
      written.

## Demo

- [ ] At phone width: add an opponent, a court and a tag, log a planned
      match, edit it to add a score, and delete it.
