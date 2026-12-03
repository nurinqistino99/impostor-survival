# Developing Impostor Survival

Players use the installer (see [README.md](README.md)). This file is for people who change the code.

## Getting the code

- **Collaborator:** the owner adds you under **Settings → Collaborators**; accept the e-mail invitation, then
  `git clone https://github.com/nurinqistino99/impostor-survival.git`.
- **Outside contributor:** **Fork** the repository on GitHub, clone your fork, and open a pull request to the original.

## Repository layout

```
backend/            FastAPI + SQLAlchemy + Alembic (Python 3.12)
  app/engine/       pure-Python game rules (no web, no database, no AI)
  app/api/          HTTP routes          app/services/   database logic
  app/launcher.py   installed-game launcher      app/report.py   cost and speed report
  migrations/       Alembic migrations   tests/          pytest (engine, API, report)
frontend/           Nuxt 4 + Vue 3 + Tailwind 4 + Pinia + @nuxtjs/i18n (EN/MS)
installer/          PyInstaller spec, Inno Setup script, AppImage files, build scripts
.github/workflows/  release.yml: builds both installers on a v* tag
submission/         cost report and estimate
legacy/             meter.py, report.py from the earlier Twenty Questions project (unused)
```

## Run from source

You need **Python 3.12**, **Node.js 22 LTS** (20 or newer works) and, only if you want Postgres, a PostgreSQL server
(Docker is optional). Run everything inside the project folder. The game needs **two terminals**.

1. **Settings.** Copy the template and fill in your own values. Never share or commit `.env`.

   | Windows (PowerShell) | Linux |
   |---|---|
   | `Copy-Item backend\.env.example backend\.env` | `cp backend/.env.example backend/.env` |
   | `Copy-Item frontend\.env.example frontend\.env` | `cp frontend/.env.example frontend/.env` |

   In `backend/.env` set at least `SECRET_KEY` (a long random string), `LLM_API_KEY` and `LLM_MODEL`
   (for example `gpt-4o-mini`). `OPENAI_API_KEY` / `OPENAI_MODEL` are accepted as aliases.
   Without a key the game still works and uses each word's fixed hint.

2. **Database.** The default is a SQLite file (`backend/impostor.db`), nothing to install.
   For Postgres set `DATABASE_URL=postgresql+psycopg://user:password@127.0.0.1:5432/impostor_survival` and
   `AUTO_CREATE_TABLES=false`, then create the database and tables:

   ```
   cd backend
   python scripts/create_db.py        # creates the database if missing, then: alembic upgrade head
   ```

3. **Install the backend once.**

   | Windows (PowerShell) | Linux |
   |---|---|
   | `py -3.12 -m venv .venv` | `python3.12 -m venv .venv` |
   | `.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt` | `.venv/bin/python -m pip install -r backend/requirements-dev.txt` |

   (A conda environment with Python 3.12 works the same way: `pip install -r backend/requirements-dev.txt`.)

4. **Terminal 1: backend** (from `backend/`):

   ```
   python -m uvicorn app.main:get_app --factory --reload --port 8000
   ```

   API docs: http://127.0.0.1:8000/docs (development only).

5. **Terminal 2: page** (from `frontend/`, `npm install` the first time):

   ```
   npm install
   npm run dev
   ```

6. Open **http://localhost:3000**.

### Try the installed layout without building an installer

```
cd frontend && npm run generate        # builds the static page into frontend/.output/public
cd ../backend && python -m app.launcher
```

The launcher ignores `backend/.env`, uses SQLite in the player data folder, serves the page and `/api` from one
address (`http://127.0.0.1:8401`, or the next free port) and shows the first-run setup pop-up.

## Tests

| Where | Command |
|---|---|
| Backend (engine, API, setup, report) | `cd backend` then `python -m pytest -q` |
| Frontend (i18n parity, API error mapping, validation) | `cd frontend` then `npm test` |

Backend tests use a stand-in for the model and a temporary SQLite database: they cost nothing and make no OpenAI
calls. **All tests must pass before you open a pull request.**

## Cost and speed report

```
cd backend
python -m app.report --runs 20          # asks "Continue? (y/n)"; add --yes to skip
```

Set `OPENAI_PRICE_INPUT_PER_M` and `OPENAI_PRICE_OUTPUT_PER_M` in `backend/.env` first (US dollars per million
tokens, from the provider's pricing page). The report is written to `reports/cost_report_<date>_<time>.md` and `.csv`;
`reports/` is ignored by git, so copy the two files to `submission/cost_report.md` and `submission/cost_report.csv`.

## Build the installers

Each installer is built **on its own operating system** (PyInstaller does not cross-compile).

- **Automatically:** push a tag. `.github/workflows/release.yml` runs the tests, builds on `windows-latest` and
  `ubuntu-22.04`, checks that no `sk-` key is inside, and attaches both files to a GitHub Release:

  ```
  git tag v1.0.0
  git push origin v1.0.0
  ```

  You can also run it without a tag from **Actions → release → Run workflow** (files appear under *Artifacts*).

- **By hand on Windows** (needs [Inno Setup 6](https://jrsoftware.org/isdl.php)):
  `powershell -ExecutionPolicy Bypass -File installer\build_windows.ps1 -Version 1.0.0`
  → `dist\ImpostorSurvival-Setup-1.0.0.exe`
- **By hand on Linux:** `bash installer/build_linux.sh 1.0.0` → `dist/ImpostorSurvival-1.0.0.AppImage`

Test the result on a clean machine with no Python, Node.js or Docker.

## Working rules

1. Never work on `main`: `git switch -c feature/<short-name>`, commit small, push the branch, open a pull request.
2. Never commit `.env`, `reports/`, `node_modules/`, `build/`, `dist/`, installer files or a key. Before pushing, both
   checks must print nothing:

   ```
   git ls-files | findstr /R "\.env$"              (Linux: git ls-files | grep -E '(^|/)\.env$')
   git grep -n -I -E "sk-[A-Za-z0-9_-]{20,}"
   ```

3. A pull request says what changed and how you checked it. Another team member reviews it before it is merged.
4. New settings go in `backend/.env.example` with an empty value; real values stay in your own `.env`
   (or, for the installed game, in the player's `settings.json`).
5. If you change an endpoint, a port or the proxy allow-list, update [ARCHITECTURE.md](ARCHITECTURE.md) in the same pull request.

## Where things live

| To change | Edit |
|---|---|
| The words, categories and fixed hints | `backend/app/engine/words.py` |
| Lives, letter/word rules, Scan, Hint, Sabotage, stations, timer, score | `backend/app/engine/rules.py` |
| The AI hint prompt, which model is called, how calls are timed and counted | `backend/app/hints.py` |
| Accounts, sessions, guests, leaderboard, achievements | `backend/app/services/*.py`, `backend/app/models.py` |
| A web endpoint | `backend/app/api/*.py`, then allow its path in `frontend/server/api/[...path].ts` |
| Settings loading (env, then `settings.json`) | `backend/app/config.py`, `backend/app/paths.py` |
| The first-run setup pop-up and the settings file | `backend/app/api/setup.py`, `frontend/app/components/SetupModal.vue`, `frontend/app/composables/useSetup.ts` |
| The arena: ship map, keyboard, word board, win/lose scenes | `frontend/app/pages/game/[id].vue`, `frontend/app/components/arena/` |
| Characters, flags, leaderboard podium | `frontend/app/components/CharacterSvg.vue`, `FlagPicker.vue`, `PodiumCard.vue` |
| All text (English and Bahasa Melayu) | `frontend/i18n/locales/en.json`, `ms.json` |
| Database schema | a new file in `backend/migrations/versions/` (and `backend/schema.sql`) |
| Installer scripts and the release workflow | `installer/`, `.github/workflows/release.yml` |
| Page styles | `frontend/app/assets/css/main.css` |
