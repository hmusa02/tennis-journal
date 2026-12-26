# Phase 5: Core frontend — requirements

Branch: `phase-05-core-frontend` · Started: 26 Dec 2026 · Target: 2 Jan 2027

## Goal

A logged-in player can list, add, edit and delete their matches, opponents,
courts and tags in the browser, comfortably on a phone. The app gets one
consistent, clean look with a tennis feel.

## Scope

1. **Pages** for matches, opponents, courts and tags, see [Pages](#pages).
2. **States**: loading, empty, error, saving and delete confirmation on
   every page, see [States](#states).
3. **Data**: the calls in `api.js` and four Zustand stores, see
   [API client and stores](#api-client-and-stores).
4. **Design**: colours, navigation and shared styles, also applied to the
   login page, see [Design](#design).
5. **Tests** for all of the above, and the README.

## Out of scope

- Any backend change. The phase 4 API is enough.
- Search, filters, pagination and statistics.
- A read-only match page. A match opens in its edit form.
- Dark mode, animations, web fonts, icon or UI libraries. No new library.
- A warning about unsaved changes, and working offline.
- The Ask page (phase 8).

## Pages

| Route               | Page            | What                                            |
|---------------------|-----------------|-------------------------------------------------|
| `/`                 | `MatchListPage` | all matches, newest first, and "Add match"      |
| `/matches/new`      | `MatchFormPage` | add a match                                     |
| `/matches/:id/edit` | `MatchFormPage` | edit or delete a match                          |
| `/opponents`        | `OpponentsPage` | list with add, edit and delete                  |
| `/courts`           | `CourtsPage`    | the same, with a surface                        |
| `/tags`             | `TagsPage`      | the same as opponents                           |

All of them need a logged-in user. An unknown path still goes to `/`.
`HomePage` is removed.

### Match list

- One card per match: date (`15 Jan 2027`), a "Planned" or "Played" badge,
  the opponent, the score if there is one, the court with its surface, the
  tags, and a preview of the notes if there are any.
- The preview is at most two lines and ends with an ellipsis when the notes
  are longer. Line breaks in the notes count as spaces there.
- The whole card is a link to the edit form.

### Match form

| Field    | Control                                                              |
|----------|----------------------------------------------------------------------|
| Opponent | select, required                                                     |
| Court    | select with the surface in brackets, required                        |
| Date     | date input, required; a new match starts with today, in the phone's timezone |
| Score    | text, optional; hint "For example 6-4 3-6 7-6(5). Leave empty for a planned match." |
| Tags     | checkboxes, any number                                               |
| Notes    | textarea, optional                                                   |

- **"+ New" next to Opponent, Court and Tags** opens a small form inside the
  page: a name, plus a surface for a court. Saving it adds the item, selects
  it and keeps everything already typed in the match. "Cancel" closes it.
  When the player has no opponents or no courts yet, it is open from the
  start.
- Pressing Enter in that small form saves only the new item, never the match.
- The form always sends all fields, because `PUT` clears what is left out.
- The player never picks the status. It follows the score.
- After saving or deleting, the player lands on `/`.
- "Delete match" is at the bottom of the edit form.
- `/matches/:id/edit` with an unknown id, or another user's match, shows
  "Match not found" and a link to the matches.

### Opponents, courts and tags

- An add form at the top and the list below it, sorted by name.
- Each row has "Edit" and "Delete". "Edit" turns that row into the same form
  with "Save" and "Cancel". Only one row is edited at a time.
- After adding, the form is empty again and ready for the next item.

## States

| State    | What the player sees                                                    |
|----------|-------------------------------------------------------------------------|
| Loading  | "Loading…" until the first data arrives                                 |
| Empty    | what is missing and what to do, for example "No matches yet" with "Add your first match" |
| Error    | the message and "Try again"                                             |
| Saving   | the button is disabled and says "Saving…", so a double tap saves once   |
| Invalid  | the server's message under the field it belongs to, which gets the focus; everything typed stays |
| Conflict | 409 for a taken name: the server's message in the form                  |

**Deleting** always asks first, in place of the buttons of that row or form:

| Item     | Question                                                            |
|----------|---------------------------------------------------------------------|
| opponent, court | `Delete Ana?`                                                |
| tag      | `Delete serve? It will also be removed from your matches.`          |
| match    | `Delete the match against Ana on 15 Jan 2027?`                      |

- The answers are "Delete" and "Cancel". While deleting, both are disabled.
- An opponent or court with matches stays in the list, and its row shows the
  server's message: "This opponent has matches and cannot be deleted". "Close"
  brings the buttons back.

## API client and stores

- `api.js` gets list, get, create, update and delete for the four resources.
  Nothing else calls `fetch`.
- Errors thrown by `api.js` also carry `fields`, for example
  `{score: "Score must be…"}`, taken from the `loc` of a 422. A message for a
  field the form does not have is shown above the buttons.
- `opponentStore`, `courtStore`, `tagStore` and `matchStore` hold `items`,
  `loading` and `error`, and have `load`, `get`, `create`, `update` and
  `remove`. They share one small helper.
- A page loads its lists every time it opens, and a list is loaded again
  after each change. The server stays the only place that sorts, and a
  renamed opponent is never shown with the old name.
- **The stores are emptied when the token changes.** Otherwise the next
  person to log in on the same phone could see the previous user's matches
  for a moment. An answer that arrives after a logout is ignored.

## Design

Clean and modern: a light background, white cards with rounded corners,
generous spacing, one accent colour. The tennis feel comes from court green,
ball yellow, a small tennis ball next to the app name, and a coloured dot for
each surface.

| Use                          | Colour    | Contrast                     |
|------------------------------|-----------|------------------------------|
| background                   | `#f5f7f2` |                              |
| cards                        | `#ffffff` |                              |
| text                         | `#1f2933` | 13.7 on the background       |
| secondary text               | `#52606d` | 6.0 on the background        |
| header                       | `#14532d` | 9.1 with white text          |
| buttons and links            | `#1b7a3a` | 5.4 with white text          |
| accent (ball, active tab, "Planned") | `#d7f205` | 11.7 with dark text, 7.2 on the header |
| "Played" badge               | `#dcefe1` | 7.6 with the header green    |
| errors and delete            | `#b42318` | 6.6 on white                 |
| surface dots: clay, hard, grass, carpet | `#c2562d`, `#2563a8`, `#3f8f3a`, `#7a4e9e` | at least 4.0 on white |

- Yellow is only a background or sits on dark green, never text on white.
- Colour is never the only signal: badges and surfaces always have a word.
- Colours, spacing and radius are CSS variables in `styles.css`. The login
  page uses the same ones.
- Text is at least 16px, small labels at least 12px. The system font stays.

**Navigation**

- Phone: a top bar with the app name, email and "Log out", and a tab bar
  fixed at the bottom with an icon and a label for Matches, Opponents, Courts
  and Tags. It leaves room for the iPhone home indicator and never covers
  content.
- From 768px: the same links are in the top bar, and there is no bottom bar.
- The current page is marked, also for screen readers.
- A new page opens at the top; the browser's back button keeps the position.

**Layout and accessibility**

- Base styles for 360px, no horizontal scrolling, also with 100-character
  names. Touch targets at least 44px.
- Every field has a label, errors are linked to their field, and the whole
  app works with a keyboard and a visible focus ring.

## Decisions

- **Add an opponent or court inside the match form** (chosen by the user).
  `mission.md` wants a new user to save a first match in under a minute.
  Tags get the same button, because it is the same small component.
- **Court green and ball yellow** (chosen by the user).
- **Bottom tab bar on phones** (chosen by the user). "Ask" fits as a fifth
  tab in phase 8.
- **Delete confirmation is part of the page**, not `window.confirm` or a
  modal. It looks like the rest of the app, works on every phone and is easy
  to test.
- **Notes preview on the match list** (asked for by the user). It is cut off
  with CSS, so it fits two lines on every screen width.
- **Validation rules stay on the server**, as in phase 3. The browser only
  checks that required fields are filled in.
- **One shared list page component** for opponents, courts and tags, because
  they differ only in texts and the surface field. The three pages only
  configure it.
- **Icons are a few small inline SVGs**, so no icon library is needed.
- **`tech-stack.md` and `roadmap.md` are updated** with the "+ New" forms,
  the store rules, the `fields` of errors and the design rules.
