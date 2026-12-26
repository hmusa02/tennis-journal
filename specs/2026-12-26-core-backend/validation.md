# Phase 4: Core backend — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run.

## Spec and constitution

- [ ] The user approved this spec before any application code was written.
- [ ] `requirements.md`, `plan.md` and `validation.md` match what was built.
- [ ] `tech-stack.md`, `roadmap.md` and `CLAUDE.md` reflect the phase's
      decisions.
- [ ] Every task group in `plan.md` is one commit on the branch.
- [ ] No frontend file, migration or new library is part of the branch.

## Create, read, update and delete (automated tests)

- [ ] Opponents, courts, tags and matches: create 201, list and get 200,
      update 200, delete 204, and 404 after the delete.
- [ ] Lists are sorted as specified and are empty (`[]`) for a new user.
- [ ] A match returns its opponent, court and tags, and tags can be added,
      changed and removed.
- [ ] Status follows the score on create and update, and a client cannot set
      it.
- [ ] PUT clears `score`, `notes` and tags that are left out.
- [ ] `updated_at` changes also when only the tags change.

## Ownership (automated tests)

- [ ] User B gets 404 on GET, PUT and DELETE of user A's opponent, court,
      tag and match, and the item stays unchanged.
- [ ] User A's items never appear in user B's lists.
- [ ] User A's opponent, court or tag id in user B's match body returns 422,
      and nothing is saved.
- [ ] Every new endpoint returns 401 without a token.

## Validation and conflicts (automated tests)

- [ ] Every rule in the validation table of `requirements.md` has a test for
      an accepted and a refused value.
- [ ] An id over 2147483647 and a NUL character return 422, not 500.
- [ ] A duplicate name returns 409, ignoring case, on create and update.
- [ ] Deleting an opponent or court that has matches returns 409 and deletes
      nothing.
- [ ] Deleting a tag removes it from its matches; the matches stay.

## Services layer

- [ ] Nothing in `app/services/` imports FastAPI.
- [ ] The four new routers contain no database queries.
- [ ] Every service function that reads or writes data takes the `user_id`.

## Tests and CI

- [ ] `pytest` passes locally.
- [ ] `npm test` and `npm run build` still pass locally.
- [ ] CI is green on the phase 4 pull request.

## README

- [ ] The README describes the core API and how to try it in Swagger.
- [ ] The README steps work as written against the current code.

## Demo

- [ ] In Swagger: create an opponent, a court and two tags, add a planned
      match, add a score and watch it become played.
- [ ] A second user gets 404 on the first user's match.
