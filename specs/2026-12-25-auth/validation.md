# Phase 3: Authentication — validation

The branch can be merged only when every box is checked. Boxes are ticked
only for checks that were actually run.

## Spec and constitution

- [ ] The user approved this spec before any application code was written.
- [ ] `requirements.md`, `plan.md` and `validation.md` match what was built.
- [ ] `tech-stack.md` reflects the phase's decisions.
- [ ] Every task group in `plan.md` is one commit on the branch.

## Register

- [ ] A valid registration returns 201 and never the password or its hash.
- [ ] The database holds a bcrypt hash and a trimmed, lowercase email.
- [ ] A taken email returns 409, also in another letter case.
- [ ] An invalid email or a missing field returns 422.
- [ ] Password length: 7 characters, 73 × `a` and 37 × `č` return 422;
      8 characters, 72 × `a` and 36 × `č` return 201.
- [ ] A 422 response never contains the submitted password.

## Login and protected endpoints

- [ ] The right password returns a token that works on `/api/auth/me`.
- [ ] A wrong password and an unknown email return the same 401.
- [ ] A password over 72 bytes at login returns 401, not 500.
- [ ] `/api/auth/me` returns 401 for a missing, malformed, wrongly signed,
      unsigned or expired token, and for a deleted user.
- [ ] Every `/api` endpoint except health, register and login returns 401
      without a token (automated).
- [ ] The app refuses to start without `JWT_SECRET`, with a short one, and
      with the example value in production.

## Frontend

- [ ] `/` without a token redirects to `/login`.
- [ ] Login and register land on `/`, and a reload keeps the user logged in.
- [ ] Logout deletes the token from `localStorage` and `/` is closed again.
- [ ] An expired or invalid token leads to `/login`.
- [ ] With the backend stopped, a logged-in user sees an error and "Try
      again", and stays logged in.
- [ ] The form shows loading, wrong password, email taken and password
      length errors as readable messages.
- [ ] The show/hide password button works in both modes.
- [ ] Only the token is in `localStorage`.
- [ ] The login and home pages work at 360px and 1280px without horizontal
      scrolling, and touch targets are at least 44px.

## Tests and CI

- [ ] `pytest` passes locally.
- [ ] `npm test` and `npm run build` pass locally.
- [ ] CI is green on the phase 3 pull request.

## README

- [ ] The README covers the new variables, generating a secret, logging in
      and using a token in Swagger.
- [ ] A fresh clone, set up by following the README, runs and passes all
      tests.

## Demo

- [ ] Register, land on an empty protected home page, log out, try to open
      `/` and get sent to `/login`, then log in again.
