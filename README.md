# Impostor Survival – Airlock Escape

**Guess the word. Escape the airlock.**
*Six lives. One word. One escape pod.*

Impostor Survival is a word-guessing survival game with a cartoon space-impostor theme. You are a crewmate
trapped on a spaceship. A secret word is hidden behind blanks; every correct letter moves your character
through the ship from the Cafeteria toward the Escape Pod. Every wrong letter gets you zapped by a cartoon
laser. Run out of lives, or out of time, and the airlock opens. The rules are decided by the game's Python
backend; an AI model (OpenAI) is used only to write the optional hint sentence.

---

## Play the game (players)

> **Download, run, install, play.** No Python, Node.js, Docker or database to set up.

1. **Download** the installer for your system from the
   **[Releases page](https://github.com/nurinqistino99/impostor-survival/releases/latest)**:

   | System | File |
   |---|---|
   | Windows 10 / 11 (64-bit) | `ImpostorSurvival-Setup-<version>.exe` |
   | Linux (64-bit, Ubuntu 22.04+ / Debian 12+) | `ImpostorSurvival-<version>.AppImage` |

2. **Run it.**
   - *Windows:* double-click the `.exe`, then **Next**, **Install**, **Finish**. The installer is not code-signed, so
     Windows may show **"Windows protected your PC"**: click **More info**, then **Run anyway**.
   - *Linux:* right-click the `.AppImage` → **Properties** → **Permissions** → tick **Allow executing file as
     program** (or run `chmod +x ImpostorSurvival-*.AppImage`), then double-click it.
3. **Open the game** from the Start menu or the desktop icon (Windows), or by double-clicking the AppImage (Linux).
   A small window opens (keep it open while you play) and your browser opens the game at `http://127.0.0.1:8401`.
4. **First time only:** a **Game setup** pop-up appears before the login page.
   - Paste **your own OpenAI API key** ([where do I get a key?](https://platform.openai.com/api-keys)) and press
     **Test key**. **Save and play** unlocks when the test passes.
   - *Optional:* add an email address and an **app password** if you want **Forgot password** to work
     (Gmail: Google Account → Security → 2-Step Verification → App passwords). Press **Test email**.
   - Or press **Skip email**. The game works fully, but a forgotten password cannot be recovered.

   ![Game setup pop-up](docs/setup-popup.png)

5. **Create an account and play.** You can also press **Play as Guest** to try one mission without an account.

### Rules

- A secret English word (4–12 letters) is chosen; you see its **category** and the blanks.
- You have **6 lives** and a **3-minute countdown** per mission.
- **Guess a letter:** a correct letter opens every matching blank. A wrong letter costs **1 life**.
  Guessing a letter twice is refused and costs nothing.
- **Guess the full word:** right = instant win. Wrong = **2 lives**.
- **Scan** (once per mission): pick a letter and learn how many times it appears. No life cost, −100 points on a win.
- **Hint** (once, after 2 wrong guesses): a one-sentence clue written by the AI. Costs 1 life if you have more than 1.
- **Sabotage:** after a wrong guess, one random letter may be locked until your next move (red lights).
- **Ship map:** Cafeteria → Reactor → Electrical → Navigation → Airlock → Escape Pod. Your character walks forward
  as you open letters and never walks back.
- **Win:** open every letter or guess the word. **Lose:** lives reach 0 or the countdown reaches 0.
- **Score on a win:** `100 × lives left + 50 × letters still hidden before the winning move − 100 if Scan was used + 2 × seconds left`.
  A loss or an abandoned mission scores 0.
- Guests get **one** mission, no Player ID, no leaderboard place and no achievements. Create an account to keep playing.

### Controls

| Key | Action |
|---|---|
| **A–Z** | Guess a letter (or click the on-screen keyboard) |
| **Enter** | Guess the full word typed in the word box |
| **Esc** | Pause menu (Resume, Sound, How to play, Exit to Lobby, Abandon) |
| **F11** | Full screen (browser) |

### What it costs you

The OpenAI key is **yours** and OpenAI charges **your** account. The game calls the model (`gpt-6-luna`) only for the
Hint, at most once per mission. Measured average: **about $0.000088 per game**, i.e. under one US cent per 100 games
(see [`submission/cost_report.md`](submission/cost_report.md)). A Hint takes about 2.6 seconds to appear.

### Where your data lives

| | Windows | Linux |
|---|---|---|
| Settings (`settings.json`: key, optional email) | `%APPDATA%\ImpostorSurvival\` | `~/.config/impostor-survival/` |
| Game database (`impostor.db`: accounts, games, leaderboard) | same folder | same folder |

The settings file is readable only by your user. The key never leaves your computer except to call OpenAI,
and the browser only ever sees it masked (`••••abcd`). Updating the game keeps your data.

### Uninstall

- *Windows:* Settings → Apps → **Impostor Survival** → Uninstall (or Start menu → Uninstall Impostor Survival).
  It asks **"Also remove my data?"**; the default is **No**.
- *Linux:* delete the `.AppImage`. To remove your data too: `rm -rf ~/.config/impostor-survival`.

### Troubleshooting

| Problem | Fix |
|---|---|
| The page does not open | Look at the game window: it shows the address (for example `http://127.0.0.1:8402`). Open it in your browser. |
| "Port in use" / a different port | Normal: the game picks a free port if 8401 is busy. Close older game windows to get 8401 back. |
| Key rejected | Press **Test key** again with a working key; check you have credit at platform.openai.com → Billing. |
| I want to change my key or email | In the game: **Settings → Game setup → Change key or email**. |
| "Password reset is off" | You skipped email. Add an email and app password in **Settings → Game setup**. |
| Windows blocked the installer | Click **More info → Run anyway** (the installer is not code-signed). |

---

## For developers

See **[DEVELOPING.md](DEVELOPING.md)** (run from source, tests, installers, pull requests) and
**[ARCHITECTURE.md](ARCHITECTURE.md)** (how the page talks to the backend).