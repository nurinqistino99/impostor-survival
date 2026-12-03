# Impostor Survival – Airlock Escape

**"Guess the word. Escape the airlock."**

Six lives. One word. One escape pod.

> Status: Phases 1–4 are written (engine, backend, frontend foundation, game arena + history + tutorial).
> Phase 5 (leaderboard page, 404/error pages, Docker/deploy) comes next.

```
impostor-survival/
├── legacy/                  meter.py, report.py from the old Twenty Questions project (untouched, unused)
├── frontend/                Phase 3: Nuxt 4 + Vue 3 + Tailwind 4 + Pinia + @nuxtjs/i18n (EN/MS)
│   ├── app/pages/           landing, login, register, forgot/reset password, lobby, character, profile, settings, terms, privacy
│   ├── app/components/      CharacterSvg (6 original SVG characters), FlagPicker, CrewIdCard, StarField, ...
│   ├── app/stores/          auth (visitor / guest / user), toast
│   ├── i18n/locales/        en.json, ms.json (same keys)
│   ├── server/api/[...path].ts   forwards /api/* to FastAPI so cookies stay same-site
│   └── tests/               vitest: i18n parity, API error mapping, validation
└── backend/
    ├── app/
    │   ├── engine/          Phase 1: pure-Python rules (no web, no DB, no AI)
    │   │   ├── words.py     45 words in 5 categories, each with a fixed hint
    │   │   └── rules.py     letters, word guess, Scan, Hint, Sabotage, stations, score
    │   ├── api/             FastAPI routers (auth, guest, users, games, leaderboard, health)
    │   ├── services/        accounts, games, leaderboard, profiles (DB logic)
    │   ├── models.py        SQLAlchemy 2 models
    │   ├── db.py            engine + sessions (SQLite or Postgres)
    │   ├── deps.py          cookies, owner (user / guest), client IP
    │   ├── ratelimit.py     rate limits (Redis or DB table)
    │   ├── hints.py         optional AI hint text (checked by the engine)
    │   ├── emailer.py       EN / MS email templates, dev or SMTP
    │   ├── config.py        settings from .env
    │   └── main.py          create_app()
    ├── migrations/          Alembic (0001_initial)
    ├── tests/engine/        Phase 1 tests (no packages needed except pytest)
    ├── tests/api/           Phase 2 tests (FastAPI TestClient + SQLite)
    ├── requirements.txt / requirements-dev.txt
    └── .env.example
```

---

## Panduan ujian (Bahasa Melayu)

Semua arahan di bawah untuk **Windows PowerShell**. Jalankan dari folder `backend`.

### 1. Sediakan persekitaran (sekali sahaja)

```powershell
cd impostor-survival\backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
copy .env.example .env
```

Buka `.env` dan tukar `SECRET_KEY` kepada teks rawak yang panjang. Untuk dev, biarkan
`DATABASE_URL=sqlite:///./impostor.db` dan `EMAIL_MODE=dev`.

> Jika `.env` lama anda (dari projek Twenty Questions) ada `OPENAI_API_KEY` atau kata laluan DB,
> **jangan** kongsi fail itu. Kalau sudah pernah dihantar ke mana-mana, tukar (rotate) kunci itu.

### 2. Uji Fasa 1 – enjin permainan sahaja

```powershell
.\.venv\Scripts\python.exe -m pytest tests\engine -q
```

Jangkaan: `46 passed`. Ujian ini tidak perlukan pangkalan data atau internet.

### 3. Uji Fasa 2 – backend penuh

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Ini menjalankan semua ujian: enjin, auth, tetamu (guest), pemilikan permainan, papan
pendahulu, pencapaian, serentak (concurrency), had kadar (rate limit) dan migrasi Alembic.
Setiap ujian guna fail SQLite sementara, jadi data anda tidak terusik.

Jalankan satu fail atau satu ujian sahaja:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\api\test_auth.py -q
.\.venv\Scripts\python.exe -m pytest tests\api\test_games_api.py -k sabotage -q
.\.venv\Scripts\python.exe -m pytest -q -x        # berhenti pada kegagalan pertama
```

Kalau ada ujian gagal, salin **keseluruhan** output merah dan hantar kepada saya.

### 4. Cipta jadual pangkalan data dengan Alembic

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Selamat dijalankan berulang kali. (Dalam mod dev, `AUTO_CREATE_TABLES=true` juga
mencipta jadual secara automatik.)

### 5. Main melalui pelayar (tanpa frontend lagi)

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:get_app --factory --reload --port 8000
```

Buka **http://127.0.0.1:8000/docs** (Swagger UI). Cuba aliran ini:

1. `POST /guest/session` → Try it out → Execute (anda kini tetamu `GUEST-####`).
2. `POST /games` → dapat `id` permainan. Perhatikan `pattern` (kosong) dan `secret_word: null`.
3. `POST /games/{id}/guess-letter` dengan `{"letter": "E"}`.
4. Teka huruf salah 2 kali, kemudian `POST /games/{id}/hint`.
5. `POST /games/{id}/scan` dengan `{"letter": "A"}` (sekali sahaja).
6. `POST /games/{id}/guess-word` dengan `{"word": "ROCKET"}`.
7. Bila menang/kalah, `secret_word` baru akan muncul.

Untuk akaun berdaftar: `POST /auth/register` dengan
`{"username":"pilot1","email":"pilot1@example.com","password":"Sup3rSecret!","confirm_password":"Sup3rSecret!"}`,
kemudian main seperti di atas dan lihat `GET /leaderboard` dan `GET /users/me/summary`.

Lupa kata laluan: `POST /auth/forgot-password` → pautan reset dicetak di **terminal** uvicorn
(kerana `EMAIL_MODE=dev`). Salin `token` dari pautan itu ke `POST /auth/reset-password`.

Semak kesihatan: `GET /health` → `{"status":"ok","database":"ok"}`.

### 6. Jalankan frontend (Fasa 3)

Perlukan **dua terminal**.

**Terminal 1 – backend** (folder `backend`, conda `game`):
```powershell
python -m uvicorn app.main:get_app --factory --reload --port 8000
```

**Terminal 2 – frontend** (folder `frontend`):
```powershell
cd ..\frontend
copy .env.example .env
npm install
npm test
npm run dev
```

Buka **http://localhost:3000**. Semua panggilan ke `/api/...` diteruskan oleh Nuxt ke
`http://127.0.0.1:8000`, jadi kuki log masuk berfungsi tanpa masalah CORS.

Senarai semak manual Fasa 3:

1. Landing: tagline ditaip, watak terapung, demo mini berulang, butang **Main Sekarang** buka 3 pilihan.
2. **Main sebagai Tetamu** → terus ke Pusat Kawalan dengan sepanduk `GUEST-####`.
3. **Daftar**: cuba nama pendek / e-mel salah / kod tak sama (ralat merah muncul). Bila fokus pada kod akses, watak tutup mata.
   Selepas daftar: pilih watak + bendera → kad Pas Krew dengan ID `IMP-######`.
4. **Log masuk** dengan kod salah → laser kecil, panel bergegar, jalur merah. Kod betul → pintu airlock, masuk lobi.
5. **Pusat Kawalan**: statistik kira naik, butang **Lancar Misi** berdenyut.
6. **Tetapan**: tukar nama pengguna (semakan langsung), watak, bendera, bunyi + **Uji laser**, bahasa BM/EN,
   tukar kod akses, log keluar peranti lain, padam akaun.
7. **Lupa kod akses** → pautan dicetak di Terminal 1 → buka pautan → tetapkan kod baharu.
8. Tukar bahasa di bar atas → semua teks bertukar ke Bahasa Melayu.

Senarai semak Fasa 4 (arena):

1. **Lancar Misi** → arena: peta kapal, papan perkataan, papan kekunci A–Z, nyawa, log langkah.
2. Taip huruf dengan papan kekunci fizikal juga. Huruf betul → kotak hijau dan huruf terbalik masuk; watak berjalan ke stesen seterusnya.
3. Huruf salah → laser, watak terkena, sel nyawa retak, "WRONG GUESS!" (permainan diteruskan).
4. **Imbas** (sekali) → pilih huruf → sapuan radar dan bilangan huruf. **Petunjuk** dibuka selepas 2 tekaan salah.
5. Sabotaj: kadang-kadang satu huruf dikunci (lampu merah berkelip pada kekunci dan peta).
6. Menang → watak masuk kapsul, kapsul melancar, konfeti, "YOU SURVIVED!", skor dikira naik. Kalah → airlock terbuka, "ELIMINATED", perkataan didedahkan. Ada butang **Langkau animasi**.
7. **Menu** (atau Esc): Sambung, Bunyi, Cara bermain, Keluar ke Lobi (misi kekal disimpan), Tinggalkan misi.
8. Muat semula halaman di tengah permainan → keadaan dipulihkan dari pelayan.
9. **Sejarah**: tapis Menang/Kalah/Ditinggalkan, susun ikut tarikh/skor, klik untuk lihat setiap langkah.

Belum ada (Fasa 5): `/leaderboard`, halaman 404/ralat khas, Docker dan DEPLOY.md.

Jika `npm install` gagal kerana versi Node terlalu baharu (anda guna v26), pasang Node 22 LTS.

### 7. Guna PostgreSQL (pilihan)

```powershell
# .env
DATABASE_URL=postgresql+psycopg://impostor:impostor@localhost:5432/impostor
AUTO_CREATE_TABLES=false
```

Kemudian `alembic upgrade head` dan jalankan uvicorn seperti biasa.

---

## Game rules (enforced in `app/engine/rules.py`)

| Move | Rule |
|---|---|
| Letter | One A–Z letter. Already guessed → 409, no cost. Locked by sabotage → 409, no cost. Wrong → −1 life. |
| Word | A–Z only and same length as the secret (else 422, no cost). Right → win. Wrong → −2 lives (never below 0). |
| Scan | Once. Reveals how many times an unguessed letter appears. No life cost, −100 points on a win. |
| Hint | Once, after ≥ 2 wrong guesses. Costs 1 life only if lives > 1. AI text is rejected if empty, > 200 chars or contains the word (also spelled with gaps). Falls back to the fixed hint. |
| Sabotage | After a wrong guess, probability `SABOTAGE_PROBABILITY` (0.4). Locks one unguessed letter until the next valid move. Seeded RNG, saved in `games.locked_letter` and as a `sabotage` row in `game_moves`. Never blocks word guesses. |
| Station | `min(floor(opened/unique × 5), 4)` while active, 5 on a win, never decreases. |
| Score | Win: `100 × lives + 50 × unopened letters before the winning move − 100 × scan`, min 0. Loss/abandon: 0. |

The AI only writes hint text. It never decides correctness, lives, score, status or station.

## API summary

All errors: `{"code": "...", "message": "..."}`.

- Auth: `POST /auth/register|login|logout|logout-all|forgot-password|reset-password`, `GET /auth/me`
- Guest: `POST /guest/session`, `GET /guest/me`
- Profile: `GET /users/me`, `GET /users/me/summary`, `GET /users/username-available?name=`,
  `PATCH /users/me/username|password|character|country|preferences`, `DELETE /users/me`
- Game: `POST /games`, `GET /games?status=&sort=&page=&page_size=`, `GET /games/latest`, `GET /games/{id}`,
  `POST /games/{id}/guess-letter|guess-word|scan|hint|abandon`
- `GET /leaderboard?page=&page_size=&q=`, `GET /health`, `GET /meta`

## Security notes

- Passwords: argon2. Session, guest and reset tokens are random and stored only as HMAC-SHA256 hashes.
- Cookies: HttpOnly, SameSite=Lax, Secure in production. Server-side session rows (logout, log out all).
- CSRF: SameSite cookies + Origin/Referer check on POST/PATCH/DELETE against `CORS_ORIGINS`.
- `secret_word` is removed by the serializer for every `in_progress` game.
- One active game per owner (partial unique index). Concurrent moves are protected by
  `SELECT … FOR UPDATE` on Postgres plus optimistic versioning (`games.version`) with retry, which also covers SQLite.
- Rate limits, lockout after 5 failed logins per account+IP (and 20 per IP), daily game caps, accounts-per-IP cap,
  disposable-email blocklist, optional Turnstile, `X-Forwarded-For` only from `TRUSTED_PROXIES`.
- API docs are disabled when `APP_ENV=production`. Production refuses to start with the dev `SECRET_KEY`.
