# Phase 3: Authentication — requirements

Branch: `phase-03-auth` · Started: 25 Dec 2026 · Target: 29 Dec 2026

## Goal

A user can register, log in and log out with email and password. Protected
API endpoints and React pages are closed to everyone else.

## Scope

1. **API**: `POST /api/auth/register`, `POST /api/auth/login` and
   `GET /api/auth/me`, see [API](#api).
2. **Security** (`backend/app/security.py`): `verify_password`,
   `create_access_token` and the `get_current_user` dependency, next to the
   existing `hash_password`.
3. **Settings**: `JWT_SECRET` and `JWT_EXPIRE_MINUTES`.
4. **Frontend**: `authStore`, the token and 401 handling in `api.js`, the
   login/register page, a route guard, a nav bar with a logout button and an
   empty home page, see [Frontend](#frontend).
5. **Tests** for all of the above, and the README.

## Out of scope

- Roles, password reset, password change, email verification, refresh
  tokens, social login.
- A server logout endpoint or a token denylist. Logout deletes the token in
  the browser.
- Rate limiting and account lockout.
- Opponents, courts, tags and matches: API in phase 4, pages and their nav
  links in phase 5.
- Any database change. The `users` table from phase 2 is enough, so there is
  no migration.
- Going back to the originally requested page after login.

## API

| Method | Path                 | Auth | Success                               | Errors   |
|--------|----------------------|------|---------------------------------------|----------|
| POST   | `/api/auth/register` | no   | 201 `{id, email, created_at}`         | 409, 422 |
| POST   | `/api/auth/login`    | no   | 200 `{access_token, token_type}`      | 401, 422 |
| GET    | `/api/auth/me`       | yes  | 200 `{id, email, created_at}`         | 401      |

Both POST endpoints take JSON `{email, password}`.

### Register

- The email must be valid. It is trimmed and stored lowercase.
- The password is used exactly as typed, never trimmed. Rules:

| Rule                      | Counted in    | Message                                 |
|---------------------------|---------------|-----------------------------------------|
| at least 8                | characters    | `Password must be at least 8 characters` |
| at most 72                | UTF-8 bytes   | `Password must be at most 72 bytes (letters like č and emoji count as more than one)` |

  So 72 × `a` is accepted, 73 × `a` is refused, 36 × `č` (72 bytes) is
  accepted and 37 × `č` (74 bytes) is refused.
- An email that is already registered, in any letter case, returns 409
  `Email already registered`.

### Login

- The email is matched ignoring case and surrounding spaces.
- A wrong password and an unknown email return the same 401
  `Invalid email or password`.
- The register password rules are not applied here. A password that is too
  short or over 72 bytes cannot match any account, so it is a plain 401.
- Login returns only the token. The client gets the user from `/me`.

### Protected endpoints

- They depend on `get_current_user`, which reads
  `Authorization: Bearer <token>` and returns the `User`.
- 401 `Not authenticated`: no header, or not a bearer token.
- 401 `Invalid or expired token`: bad signature, expired, malformed, missing
  `sub` or `exp`, another algorithm, or a user that no longer exists.
- Every 401 carries `WWW-Authenticate: Bearer`.

### Token and settings

- JWT, HS256, with `sub` (the user id as a string) and `exp`.

| Variable             | Default | Rule                                              |
|----------------------|---------|---------------------------------------------------|
| `JWT_SECRET`         | none    | required, at least 32 characters; the example value is refused when `APP_ENV=production` |
| `JWT_EXPIRE_MINUTES` | `10080` | 7 days; must be positive                          |

### Validation errors never repeat the password

By default FastAPI's 422 response repeats the submitted value in an `input`
field, which here is the password. One exception handler in `main.py` removes
`input` from every 422. The rest of the standard shape stays.

## Frontend

### `api.js`

- `request(path, { method, body, token })` sends JSON and, when there is a
  token, the `Authorization` header.
- For a 422, whose `detail` is a list, the error message is made of the
  `msg` texts, so the form can show them.
- A 401 on a request **sent with a token** calls the registered
  "unauthorized" handler. A 401 from login has no token, so a wrong password
  only shows an error.

### `authStore`

- State: `token`, `user`. Actions: `register`, `login`, `loadUser`,
  `logout`.
- Only `token` is saved in `localStorage`.
- `register` creates the account and then logs in with the same data.
- `logout` clears the token and the user. It is also the "unauthorized"
  handler.

### Pages

| Route    | Who           | What                                                    |
|----------|---------------|---------------------------------------------------------|
| `/login` | logged out    | `AuthPage`; a logged-in user is sent to `/`             |
| `/`      | logged in     | `HomePage`: an empty state, "No matches yet"            |
| other    | everyone      | sent to `/`                                             |

- **`AuthPage`**: one form with a toggle between "Log in" and "Register",
  an email field, a password field and a show/hide password button.
  - The password is hidden at first. Register shows the hint "At least 8
    characters".
  - While sending, the submit button is disabled and says so.
  - Errors show the server's message. Switching mode clears the error.
  - If the account is created but the login after it fails, the form
    switches to "Log in" and shows the error.
  - After success the user always lands on `/`.
- **`RequireAuth`**: the guard around every protected page.
  - Without a token it redirects to `/login`.
  - With a token it loads the user from `/me` first and shows a loading
    state.
  - On a 401 the user is logged out and lands on `/login`.
  - On any other failure (server down) it keeps the token and shows the
    error with a "Try again" button.
- **`NavBar`**: the app name, the user's email and a "Log out" button, on
  every protected page.
- Mobile-first from 360px, touch targets at least 44px.

## Decisions

- **7-day tokens** (chosen by the user) instead of the 60 minutes in
  `tech-stack.md`. There are no refresh tokens, and 60 minutes would mean
  logging in before almost every match. Accepted trade-off: logout does not
  invalidate a token on the server, so a stolen one works for up to 7 days.
- **Show/hide password button** (chosen by the user) instead of a "repeat
  password" field. There is no password reset, so a typo must be easy to
  spot.
- **Always `/` after login** (chosen by the user). It is the only protected
  page in this phase.
- **The password rules live only on the server.** The form shows the
  server's message instead of repeating the byte count in JavaScript.
- **Bytes, not characters, for the maximum.** Phase 2 found that bcrypt
  refuses more than 72 bytes. `bcrypt.checkpw` raises the same error, so
  `verify_password` returns `False` for it instead of causing a 500.
- **409 reveals that an email is registered.** Without email verification
  there is no simple way around it, so hiding it elsewhere (for example with
  constant-time login) would gain nothing.
- **Duplicate emails are caught from the unique constraint**, not from a
  query before the insert, so two registrations at the same moment cannot
  cause a 500.
- **`HTTPBearer` for the header**, so Swagger gets an "Authorize" button
  where a token can be pasted. The OAuth2 password form does not fit the
  JSON login.
- **`HealthPage` is removed**, with `getHealth`. It was the phase 1
  placeholder for `/`. `GET /api/health` stays.
- **New library:** `zustand` 5, already listed in `tech-stack.md`. Tests use
  React Testing Library's `fireEvent`, so `user-event` is not needed.
- **`tech-stack.md` is updated** with the token lifetime, the `JWT_SECRET`
  rules, the login behaviour, the 422 shape and the form details.
