# Phase 3: Authentication — plan

Each task group ends in exactly one local commit. Nothing is pushed by
Claude; the user pushes and opens the pull request. Groups 1 to 5 start only
after the user approves this spec.

## 0. Phase spec

- Write `requirements.md`, `plan.md` and `validation.md` in this folder.
- Update `tech-stack.md`: 7-day tokens, the `JWT_SECRET` rules, the login
  behaviour, 422 without `input`, and the auth form details.

Commit: `Add phase 3 authentication spec`

## 1. Passwords, tokens and settings

- `app/config.py`: `jwt_secret` and `jwt_expire_minutes` with their rules.
- `backend/.env.example` and the backend job in `ci.yml`: the new variables.
- `app/security.py`: `verify_password(password, password_hash) -> bool` and
  `create_access_token(user_id) -> str`.
- Tests:
  - `tests/test_security.py`: the right password verifies and a wrong one
    does not; a password over 72 bytes or with invalid Unicode returns
    `False` without raising; the token holds `sub` as a string and expires
    after `JWT_EXPIRE_MINUTES`.
  - `tests/test_config.py`: a missing or short `JWT_SECRET` is refused; the
    example value is refused in production and accepted in development; an
    expiry of zero or less is refused.

Commit: `Add password verification and JWT creation`

## 2. Auth endpoints

- `app/schemas.py`: `RegisterRequest`, `LoginRequest`, `UserResponse`,
  `TokenResponse`. The two requests share the email clean-up.
- `app/security.py`: `get_current_user`.
- `app/routers/auth.py`: register, login and me, included in `main.py`.
- `app/main.py`: the 422 handler that removes `input`.
- `tests/conftest.py`: `user` and `auth_headers` fixtures, reused from
  phase 4 on.
- Tests (`tests/test_auth.py`):
  - register: 201 with the user and no hash in the response; the stored
    password is a bcrypt hash; the email is stored trimmed and lowercase
  - register 409: the same email, and the same email in other letter case
  - register 422: invalid email, missing field, 7 characters, 73 × `a`,
    37 × `č`; accepted: 8 characters, 72 × `a`, 36 × `č`
  - a 422 never contains the submitted password; invalid Unicode gives 422,
    not 500
  - login 200: the token works on `/me`; the email in another letter case
    works; a 72-byte password works
  - login 401: a wrong password and an unknown email give the same body; a
    password over 72 bytes gives 401; login 422: missing field
  - `/me` 200; 401 for no header, another scheme, a malformed token, a wrong
    signature, an expired token, `alg: none`, a missing `exp`, a missing or
    non-numeric `sub`, and a deleted user
  - every `/api` operation in the OpenAPI schema except health, register and
    login returns 401 without a token, so later phases are covered too
- Check: the full flow with `curl` against the dev server, and in Swagger
  with the "Authorize" button.

Commit: `Add register, login and current user endpoints`

## 3. API client and auth store

- `npm install zustand`.
- `src/services/api.js`: method, JSON body, token, 422 messages, the
  "unauthorized" handler, and `register`, `login`, `getMe`.
- `src/stores/authStore.js`.
- Tests:
  - `api.test.js`: the header is sent only with a token; the JSON body; the
    `msg` texts of a 422; the handler runs on a 401 with a token and does
    not run on a 401 without one
  - `authStore.test.js`: login saves the token; register then logs in; a
    failed login saves nothing; logout clears the state and `localStorage`;
    only the token is persisted; a saved token is restored

Commit: `Add auth store and token handling in the API client`

## 4. Login page, guard and nav bar

- `src/pages/AuthPage.jsx`, `src/pages/HomePage.jsx`,
  `src/components/RequireAuth.jsx`, `src/components/NavBar.jsx`, the routes
  in `App.jsx`, and mobile-first styles.
- Remove `HealthPage`, its test and `getHealth`.
- Tests:
  - `AuthPage.test.jsx`: the toggle; show/hide password; the loading state;
    wrong password; email taken; a 422 message; the error clears on toggle;
    created account with a failed login
  - `App.test.jsx`: `/` without a token goes to `/login`; `/` with a token
    shows loading and then the home page; a 401 from `/me` goes to `/login`
    and removes the token; a network error keeps the token and "Try again"
    works; `/login` with a token goes to `/`; login and register land on
    `/`; logout goes to `/login` and removes the token; an unknown path
- Check: `npm run build`, and the demo flow in a headless browser at 360px
  and 1280px against the running backend.

Commit: `Add login page, route guard and nav bar`

## 5. README and demo

- README: the new variables (existing `backend/.env` files need
  `JWT_SECRET`), how to generate a secret, how to log in, and how to use a
  token in Swagger. Replace the "API: ok" page description.
- Check: the demo from `roadmap.md`, and a fresh clone set up by following
  the README.
- Tick `validation.md` and mark phase 3 as done in `roadmap.md`.

Commit: `Document authentication and mark phase 3 as done`
