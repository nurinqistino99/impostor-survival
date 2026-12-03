from __future__ import annotations

import re

PRIMARY_TAGLINE = "Guess the word. Escape the airlock."
SECONDARY_TAGLINE = "Six lives. One word. One escape pod."
MALAY_TAGLINE = "Teka perkataan. Larikan diri dari airlock."

CHARACTERS: tuple[str, ...] = (
    "red_shadow",
    "blue_guardian",
    "purple_phantom",
    "green_phantom",
    "yellow_explorer",
    "black_agent",
)
DEFAULT_CHARACTER = "red_shadow"

LANGUAGES: tuple[str, ...] = ("en", "ms")
DEFAULT_LANGUAGE = "en"

COUNTRY_CODES: frozenset[str] = frozenset(
    """AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL
    BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW
    CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF
    GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ
    IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU
    LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC
    NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE
    RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD
    TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU
    WF WS YE YT ZA ZM ZW""".split()
)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$")
PASSWORD_MIN = 8
PASSWORD_MAX = 128
USERNAME_CHANGES_PER_DAY = 3

DISPOSABLE_EMAIL_DOMAINS: frozenset[str] = frozenset(
    {
        "mailinator.com", "10minutemail.com", "guerrillamail.com", "guerrillamail.net",
        "sharklasers.com", "yopmail.com", "tempmail.com", "temp-mail.org", "trashmail.com",
        "getnada.com", "dispostable.com", "maildrop.cc", "throwawaymail.com", "fakeinbox.com",
        "mintemail.com", "mohmal.com", "emailondeck.com", "tempinbox.com", "spamgourmet.com",
        "mailnesia.com", "moakt.com", "burnermail.io", "tempr.email", "discard.email",
    }
)

PREFERENCE_DEFAULTS: dict[str, object] = {
    "tutorial_completed": False,
    "sound": False,
    "volume": 70,
    "particles": True,
    "screen_shake": True,
    "reduce_motion": None,
}

ACHIEVEMENTS: tuple[tuple[str, str, str], ...] = (
    ("first_escape", "First Escape", "Win your first game."),
    ("perfect_run", "Perfect Run", "Win without losing any life."),
    ("streak_5", "Streak 5", "Win 5 games in a row."),
    ("no_help_needed", "No Help Needed", "Win without Scan or Hint."),
    ("close_call", "Close Call", "Win with exactly 1 life left."),
    ("speed_runner", "Speed Runner", "Win with zero wrong guesses and no Scan or Hint."),
    ("survivor_10", "Survivor x10", "Reach 10 total wins."),
    ("survivor_50", "Survivor x50", "Reach 50 total wins."),
    ("veteran", "Veteran", "Play 25 games."),
)

CATEGORIES_NOTE = "Game words are English only in this version."
