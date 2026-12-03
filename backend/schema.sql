-- Impostor Survival - Airlock Escape
-- PostgreSQL schema. Same structure as Alembic head (0001 initial, 0002 game deadline, 0003 player_id trigger).
--
-- Use EITHER this file OR Alembic, not both:
--   psql -U postgres -h 127.0.0.1 -d impostor_survival -f schema.sql
--   python -m alembic stamp head      (tells Alembic the schema is already at head)
-- Safe to run again: every statement uses IF NOT EXISTS / ON CONFLICT.

BEGIN;

CREATE TABLE IF NOT EXISTS users (
    id              VARCHAR(36)  PRIMARY KEY,
    email           VARCHAR(254) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    created_at      TIMESTAMP    NOT NULL,
    updated_at      TIMESTAMP    NOT NULL
);

CREATE TABLE IF NOT EXISTS player_profiles (
    id                   VARCHAR(36) PRIMARY KEY,
    user_id              VARCHAR(36) NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    player_id            VARCHAR(10) NOT NULL UNIQUE,
    username             VARCHAR(20) NOT NULL,
    selected_character   VARCHAR(32) NOT NULL,
    country_code         VARCHAR(2),
    language             VARCHAR(5)  NOT NULL,
    preferences          JSON        NOT NULL,
    total_games          INTEGER     NOT NULL,
    total_wins           INTEGER     NOT NULL,
    total_losses         INTEGER     NOT NULL,
    total_score          INTEGER     NOT NULL,
    username_changed_at  JSON        NOT NULL,
    created_at           TIMESTAMP   NOT NULL,
    updated_at           TIMESTAMP   NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_player_profiles_username_lower
    ON player_profiles (lower(username));

CREATE TABLE IF NOT EXISTS guest_sessions (
    id                  VARCHAR(36) PRIMARY KEY,
    token_hash          VARCHAR(64) NOT NULL UNIQUE,
    display_name        VARCHAR(20) NOT NULL,
    selected_character  VARCHAR(32) NOT NULL,
    country_code        VARCHAR(2),
    language            VARCHAR(5)  NOT NULL,
    preferences         JSON        NOT NULL,
    created_at          TIMESTAMP   NOT NULL,
    last_seen_at        TIMESTAMP   NOT NULL,
    expires_at          TIMESTAMP   NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_guest_sessions_expires_at ON guest_sessions (expires_at);

CREATE TABLE IF NOT EXISTS games (
    id                  VARCHAR(36) PRIMARY KEY,
    user_id             VARCHAR(36) REFERENCES users(id) ON DELETE CASCADE,
    guest_session_id    VARCHAR(36) REFERENCES guest_sessions(id) ON DELETE CASCADE,
    status              VARCHAR(16) NOT NULL,
    secret_word         VARCHAR(12) NOT NULL,
    category            VARCHAR(32) NOT NULL,
    lives               INTEGER     NOT NULL,
    max_lives           INTEGER     NOT NULL,
    guessed_letters     VARCHAR(26) NOT NULL,
    wrong_guesses       INTEGER     NOT NULL,
    scan_used           BOOLEAN     NOT NULL,
    scan_letter         VARCHAR(1),
    hint_used           BOOLEAN     NOT NULL,
    hint_text           VARCHAR(255),
    locked_letter       VARCHAR(1),
    station_index       INTEGER     NOT NULL,
    rng_seed            BIGINT      NOT NULL,
    score               INTEGER     NOT NULL,
    version             INTEGER     NOT NULL,
    selected_character  VARCHAR(32) NOT NULL,
    started_at          TIMESTAMP   NOT NULL,
    completed_at        TIMESTAMP,
    deadline_at         TIMESTAMP,
    CONSTRAINT ck_games_exactly_one_owner CHECK (
        (user_id IS NULL AND guest_session_id IS NOT NULL) OR
        (user_id IS NOT NULL AND guest_session_id IS NULL)
    ),
    CONSTRAINT ck_games_status CHECK (status IN ('in_progress', 'won', 'lost', 'abandoned')),
    CONSTRAINT ck_games_lives CHECK (lives >= 0)
);
-- at most one in_progress game per owner
CREATE UNIQUE INDEX IF NOT EXISTS uq_games_active_user
    ON games (user_id) WHERE status = 'in_progress';
CREATE UNIQUE INDEX IF NOT EXISTS uq_games_active_guest
    ON games (guest_session_id) WHERE status = 'in_progress';
CREATE INDEX IF NOT EXISTS ix_games_user_started  ON games (user_id, started_at);
CREATE INDEX IF NOT EXISTS ix_games_guest_started ON games (guest_session_id, started_at);

CREATE TABLE IF NOT EXISTS game_moves (
    id           SERIAL      PRIMARY KEY,
    game_id      VARCHAR(36) NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    move_number  INTEGER     NOT NULL,
    action       VARCHAR(16) NOT NULL,
    input        VARCHAR(32) NOT NULL,
    result       JSON        NOT NULL,
    created_at   TIMESTAMP   NOT NULL,
    CONSTRAINT uq_game_moves_number UNIQUE (game_id, move_number)
);
CREATE INDEX IF NOT EXISTS ix_game_moves_game_id ON game_moves (game_id);

CREATE TABLE IF NOT EXISTS sessions (
    id          VARCHAR(36) PRIMARY KEY,
    user_id     VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  VARCHAR(64) NOT NULL UNIQUE,
    remember    BOOLEAN     NOT NULL,
    created_at  TIMESTAMP   NOT NULL,
    expires_at  TIMESTAMP   NOT NULL,
    revoked_at  TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_sessions_user_id ON sessions (user_id);

CREATE TABLE IF NOT EXISTS password_reset_tokens (
    id          VARCHAR(36) PRIMARY KEY,
    user_id     VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  VARCHAR(64) NOT NULL UNIQUE,
    created_at  TIMESTAMP   NOT NULL,
    expires_at  TIMESTAMP   NOT NULL,
    used_at     TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_password_reset_tokens_user_id ON password_reset_tokens (user_id);

CREATE TABLE IF NOT EXISTS achievements (
    id           SERIAL      PRIMARY KEY,
    code         VARCHAR(32) NOT NULL UNIQUE,
    name         VARCHAR(64) NOT NULL,
    description  TEXT        NOT NULL
);

CREATE TABLE IF NOT EXISTS user_achievements (
    id              SERIAL      PRIMARY KEY,
    user_id         VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    achievement_id  INTEGER     NOT NULL REFERENCES achievements(id) ON DELETE CASCADE,
    awarded_at      TIMESTAMP   NOT NULL,
    game_id         VARCHAR(36) REFERENCES games(id) ON DELETE SET NULL,
    CONSTRAINT uq_user_achievement UNIQUE (user_id, achievement_id)
);
CREATE INDEX IF NOT EXISTS ix_user_achievements_user_id ON user_achievements (user_id);

CREATE TABLE IF NOT EXISTS rate_limit_counters (
    key         VARCHAR(255) PRIMARY KEY,
    count       INTEGER      NOT NULL,
    expires_at  TIMESTAMP    NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_rate_limit_counters_expires_at ON rate_limit_counters (expires_at);

-- a Player ID can never change
CREATE OR REPLACE FUNCTION player_id_permanent() RETURNS trigger AS $$
BEGIN
    IF NEW.player_id <> OLD.player_id THEN
        RAISE EXCEPTION 'player_id is permanent';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS trg_player_id_permanent ON player_profiles;
CREATE TRIGGER trg_player_id_permanent
    BEFORE UPDATE OF player_id ON player_profiles
    FOR EACH ROW EXECUTE FUNCTION player_id_permanent();

INSERT INTO achievements (code, name, description) VALUES
    ('first_escape',   'First Escape',   'Win your first game.'),
    ('perfect_run',    'Perfect Run',    'Win without losing any life.'),
    ('streak_5',       'Streak 5',       'Win 5 games in a row.'),
    ('no_help_needed', 'No Help Needed', 'Win without Scan or Hint.'),
    ('close_call',     'Close Call',     'Win with exactly 1 life left.'),
    ('speed_runner',   'Speed Runner',   'Win with zero wrong guesses and no Scan or Hint.'),
    ('survivor_10',    'Survivor x10',   'Reach 10 total wins.'),
    ('survivor_50',    'Survivor x50',   'Reach 50 total wins.'),
    ('veteran',        'Veteran',        'Play 25 games.')
ON CONFLICT (code) DO NOTHING;

COMMIT;
