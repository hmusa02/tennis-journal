# Phase 5: Core frontend — plan

Each task group ends in exactly one local commit. Nothing is pushed by
Claude; the user pushes and opens the pull request. Groups 1 to 5 start only
after the user approves this spec.

## 0. Phase spec

- Write `requirements.md`, `plan.md` and `validation.md` in this folder.
- Update `tech-stack.md` (stores, error fields, pages, design rules, layout)
  and phase 5 in `roadmap.md`.

Commit: `Add phase 5 core frontend spec`

## 1. API client and stores

- `src/services/api.js`: the calls for the four resources, and `fields` on
  errors.
- `src/stores/createListStore.js`: the shared helper; `opponentStore.js`,
  `courtStore.js`, `tagStore.js`, `matchStore.js`.
- Tests:
  - `api.test.js`: method, path, token and body of every call; `fields` from
    a 422, also for `tag_ids` with an index; no `fields` for a 409
  - `createListStore.test.js`: loading, success and error of `load`; a
    failed `load` keeps the items already shown; create, update and remove
    call the API and load the list again; a failed change throws and keeps
    the list; a token change empties the store; an answer that arrives after
    a logout is ignored

Commit: `Add API calls and stores for matches, opponents, courts and tags`

## 2. Design base and navigation

- `styles.css`: the colour, spacing and radius variables, cards, badges,
  buttons and form fields. `index.html`: `viewport-fit=cover` and the theme
  colour.
- `NavBar.jsx` with the tab bar, `icons.jsx`, and the login page in the new
  look.
- Tests (`App.test.jsx`): the four links; the current page has
  `aria-current`; the existing guard and logout tests still pass.
- Check: login and navigation in headless Chrome at 360px and 1280px.

Commit: `Add court green design and tab navigation`

## 3. Opponents, courts and tags pages

- `components/ListPage.jsx` (add form, rows, editing), `ItemForm.jsx` (name
  and optional surface), `ConfirmDelete.jsx`, `Field.jsx` (label, hint and
  error), `LoadError.jsx` ("Try again", also used by `RequireAuth`).
- `pages/OpponentsPage.jsx`, `CourtsPage.jsx`, `TagsPage.jsx` and their
  routes.
- Tests (`ListPage.test.jsx`, run for all three pages where they are the
  same):
  - loading, empty, error and "Try again"
  - add clears the form; edit saves; "Cancel" changes nothing; only one row
    is edited at a time
  - 422 under its field and 409 in the form, with the typed text kept
  - delete asks first; "Cancel" does not call the API; "Delete" removes the
    row; a 409 shows the server's message in that row and keeps it
  - the button is disabled while saving; the surface is sent for courts

Commit: `Add opponents, courts and tags pages`

## 4. Match list and match form

- `components/MatchCard.jsx`, `components/QuickAdd.jsx`,
  `pages/MatchListPage.jsx`, `pages/MatchFormPage.jsx`, `src/dates.js`
  (today and display format in local time), and the routes. `HomePage` is
  removed.
- Tests:
  - `dates.test.js`: today is the local date just before and after midnight;
    a date is shown as the same day in every timezone
  - `MatchListPage.test.jsx`: loading, empty, error; a card with and without
    score, tags and notes preview; the order from the server is kept; the link to the form
  - `MatchFormPage.test.jsx`:
    - add: today as the date, the full body, several tags, back to `/`
    - edit: filled in from the match; clearing score, notes and tags sends
      `null` and `[]`
    - "+ New" for opponent, court and tag: saved, selected, and the typed
      notes stay; Enter does not save the match; a 409 shows its message;
      open from the start when the list is empty
    - 422 for score under the score field; an unknown id shows "Match not
      found"; a list that fails to load shows "Try again"
    - delete: asks first, "Cancel" keeps the match, "Delete" goes to `/`

Commit: `Add match list and match form`

## 5. README and demo

- README: what the app can do now. `CLAUDE.md`: the current state.
- Check: every state and page against the real backend on a temporary
  database, in headless Chrome at 360px and 1280px, including horizontal
  scrolling, 44px targets, long names and the keyboard.
- Tick `validation.md` and mark phase 5 as done in `roadmap.md`.

Commit: `Document the core frontend and mark phase 5 as done`
