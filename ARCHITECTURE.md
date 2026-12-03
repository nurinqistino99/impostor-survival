# Architecture: how the page talks to the backend

All game rules run in Python (`backend/app/engine/rules.py`). The page only shows the game and animates it.
The AI model only writes the optional Hint sentence; it never decides correctness, lives, score or status.

## Layout 1: running from source (developers)

```
Browser ──> Nuxt dev server (localhost:3000) ──/api/... (allow-list)──> FastAPI (127.0.0.1:8000) ──> database
                 frontend/server/api/[...path].ts                          │                           (SQLite file or
                                                                           │                            PostgreSQL)
                                                                           └──> app/hints.py ──> OpenAI (Hint only)
```

- The browser only talks to `localhost:3000`. Nuxt's server route strips `/api`, checks the method and path against
  an **allow-list**, adds `X-Forwarded-For`, and proxies to FastAPI. Cookies stay same-site.
- Settings come from `backend/.env` (environment variables).

## Layout 2: the installed game (players)

```
Browser ──> FastAPI (127.0.0.1:8401, or the next free port) ──> SQLite file in the player data folder
             ├── /api/...   the same routes as above (prefix /api)
             ├── /...       the built page (nuxt generate → frontend_dist inside the installer)
             └── app/hints.py ──> OpenAI (Hint only)
```

- There is **no Nuxt server** and no Node.js at run time. `app/launcher.py` picks a free port, runs the Alembic
  migrations, starts FastAPI on `127.0.0.1` only, and opens the browser. Closing the launcher window stops the game.
- **What replaced the Nuxt allow-list:** FastAPI's own route table under the `/api` prefix. Any other `/api/...` path
  returns 404 JSON; any other path returns the page (`app/main.py → mount_frontend`).
- **Where settings are read:** `app/config.py → Settings.from_env()` reads, in order, environment variables
  (developers), then the player's `settings.json` from `app/paths.py → data_dir()`
  (`%APPDATA%\ImpostorSurvival\settings.json` on Windows, `~/.config/impostor-survival/settings.json` on Linux,
  owner-only permissions). `.env` is not read by the installed game.
- The database is `impostor.db` in the same data folder. A database trigger (`app/dbtriggers.py`, migration 0003)
  stops a Player ID from ever changing; usernames and emails are unique ignoring case (`lower(username)` index,
  emails stored lower-case).

## One move, step by step (source layout): guessing a letter

| Step | Where | What happens |
|---|---|---|
| 1 | `frontend/app/pages/game/[id].vue` | The player presses a key (or clicks it). `press()` checks the input is not locked, then calls `send('guess-letter', { letter })` |
| 2 | `frontend/app/composables/useApi.ts` | `POST /api/games/<id>/guess-letter` with `{ letter }`; the HttpOnly session cookie travels with it |
| 3 | `frontend/server/api/[...path].ts` | Checks `POST /games/<id>/guess-letter` against the allow-list, then proxies to FastAPI |
| 4 | `backend/app/main.py` (`origin_guard`) | Refuses writes whose `Origin` is not an allowed origin (CSRF check) |
| 5 | `backend/app/deps.py` | The cookie is turned into the owner (registered user or guest). No cookie → 401 |
| 6 | `backend/app/api/games.py` | Rate limit (60 moves/min per player), then `services.games.play(...)` |
| 7 | `backend/app/services/games.py` | Loads the game **for update** (404 if it belongs to someone else), checks the countdown, applies the move, saves the game row and a `game_moves` row in **one transaction**. Optimistic versioning (`games.version`) + retry means two simultaneous moves can never double-spend a life |
| 8 | `backend/app/engine/rules.py` | `guess_letter()` validates (A–Z, not repeated, not sabotage-locked), opens matching letters or removes a life, moves the station forward, maybe locks a letter (seeded sabotage), decides win/lose and the score |
| 9 | `backend/app/services/games.py` | If the game ended: score, player totals and achievements are saved in the same transaction |
| 10 | back up the same path | The **game view** returns (blanks, letters, lives, station, timer, moves). `serialize_game()` never includes the secret word while the game is in progress. The page updates, then plays the matching animation (key flash, laser, walk, win or lose scene) |

A **Hint** follows the same path; in step 7 `app/hints.py` calls the model first, and the engine rejects any AI text
that is empty, longer than 200 characters or contains the secret word (then the fixed hint is used). If OpenAI rejects
the key, the response carries `ai_warning` and the page reopens the setup pop-up.

## Endpoints the page may call

Paths are shown as the browser sees them. In the source layout Nuxt strips `/api`; in the installed game FastAPI
serves them under `/api` directly. Anything else is refused.

| Method and path | Purpose |
|---|---|
| `POST /api/auth/register`, `login`, `logout`, `logout-all`, `forgot-password`, `reset-password`; `GET /api/auth/me` | accounts and sessions |
| `POST /api/guest/session`, `GET /api/guest/me` | guest play |
| `GET /api/users/me`, `/api/users/me/summary`, `/api/users/username-available` | profile and lobby stats |
| `PATCH /api/users/me/username`, `password`, `character`, `country`, `preferences`; `DELETE /api/users/me` | profile changes, delete account |
| `POST /api/games`, `GET /api/games`, `/api/games/latest`, `/api/games/<id>` | start, list, resume a game |
| `POST /api/games/<id>/guess-letter`, `guess-word`, `scan`, `hint`, `abandon` | the moves |
| `GET /api/leaderboard`, `/api/health`, `/api/meta` | leaderboard, health check, public flags |
| `GET /api/setup/status`; `POST /api/setup/test-key`, `test-email`, `save` | first-run settings (local only) |

## Protection points

- The **API key exists only in the backend**: `backend/.env` for developers, the player's `settings.json` for the
  installed game. It never reaches the browser; the page only sees `••••` and the last four characters.
- The setup endpoints accept requests only from `127.0.0.1`/`::1`, only write `settings.json`, and are disabled
  outside the installed game.
- Sessions are random tokens in an **HttpOnly, SameSite=Lax** cookie (Secure in production); the database stores only
  an HMAC of the token. Passwords are hashed with argon2.
- The **secret word is never sent to the page** until the game is over (enforced in `serialize_game()`).
- The installed game listens on `127.0.0.1` only. State-changing requests must come from an allowed `Origin`.
- The AI prompt asks for one hint sentence; the player's input is never sent to the model, and the engine checks the
  model's text before using it.
- Rate limits, login lockout, daily game caps, a one-mission guest limit and a disposable-email blocklist slow abuse.
