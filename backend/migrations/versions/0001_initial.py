"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-03
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

ACHIEVEMENTS = [
    ("first_escape", "First Escape", "Win your first game."),
    ("perfect_run", "Perfect Run", "Win without losing any life."),
    ("streak_5", "Streak 5", "Win 5 games in a row."),
    ("no_help_needed", "No Help Needed", "Win without Scan or Hint."),
    ("close_call", "Close Call", "Win with exactly 1 life left."),
    ("speed_runner", "Speed Runner", "Win with zero wrong guesses and no Scan or Hint."),
    ("survivor_10", "Survivor x10", "Reach 10 total wins."),
    ("survivor_50", "Survivor x50", "Reach 50 total wins."),
    ("veteran", "Veteran", "Play 25 games."),
]


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_table(
        "player_profiles",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("player_id", sa.String(10), nullable=False, unique=True),
        sa.Column("username", sa.String(20), nullable=False),
        sa.Column("selected_character", sa.String(32), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=True),
        sa.Column("language", sa.String(5), nullable=False),
        sa.Column("preferences", sa.JSON(), nullable=False),
        sa.Column("total_games", sa.Integer(), nullable=False),
        sa.Column("total_wins", sa.Integer(), nullable=False),
        sa.Column("total_losses", sa.Integer(), nullable=False),
        sa.Column("total_score", sa.Integer(), nullable=False),
        sa.Column("username_changed_at", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index(
        "uq_player_profiles_username_lower",
        "player_profiles",
        [sa.text("lower(username)")],
        unique=True,
    )
    op.create_table(
        "guest_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("display_name", sa.String(20), nullable=False),
        sa.Column("selected_character", sa.String(32), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=True),
        sa.Column("language", sa.String(5), nullable=False),
        sa.Column("preferences", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_guest_sessions_expires_at", "guest_sessions", ["expires_at"])
    op.create_table(
        "games",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("guest_session_id", sa.String(36), sa.ForeignKey("guest_sessions.id", ondelete="CASCADE"), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("secret_word", sa.String(12), nullable=False),
        sa.Column("category", sa.String(32), nullable=False),
        sa.Column("lives", sa.Integer(), nullable=False),
        sa.Column("max_lives", sa.Integer(), nullable=False),
        sa.Column("guessed_letters", sa.String(26), nullable=False),
        sa.Column("wrong_guesses", sa.Integer(), nullable=False),
        sa.Column("scan_used", sa.Boolean(), nullable=False),
        sa.Column("scan_letter", sa.String(1), nullable=True),
        sa.Column("hint_used", sa.Boolean(), nullable=False),
        sa.Column("hint_text", sa.String(255), nullable=True),
        sa.Column("locked_letter", sa.String(1), nullable=True),
        sa.Column("station_index", sa.Integer(), nullable=False),
        sa.Column("rng_seed", sa.BigInteger(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("selected_character", sa.String(32), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint(
            "(user_id IS NULL AND guest_session_id IS NOT NULL) OR "
            "(user_id IS NOT NULL AND guest_session_id IS NULL)",
            name="ck_games_exactly_one_owner",
        ),
        sa.CheckConstraint("status IN ('in_progress', 'won', 'lost', 'abandoned')", name="ck_games_status"),
        sa.CheckConstraint("lives >= 0", name="ck_games_lives"),
    )
    where = sa.text("status = 'in_progress'")
    op.create_index("uq_games_active_user", "games", ["user_id"], unique=True, sqlite_where=where, postgresql_where=where)
    op.create_index("uq_games_active_guest", "games", ["guest_session_id"], unique=True, sqlite_where=where, postgresql_where=where)
    op.create_index("ix_games_user_started", "games", ["user_id", "started_at"])
    op.create_index("ix_games_guest_started", "games", ["guest_session_id", "started_at"])
    op.create_table(
        "game_moves",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("game_id", sa.String(36), sa.ForeignKey("games.id", ondelete="CASCADE"), nullable=False),
        sa.Column("move_number", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(16), nullable=False),
        sa.Column("input", sa.String(32), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("game_id", "move_number", name="uq_game_moves_number"),
    )
    op.create_index("ix_game_moves_game_id", "game_moves", ["game_id"])
    op.create_table(
        "sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("remember", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])
    achievements = op.create_table(
        "achievements",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
    )
    op.create_table(
        "user_achievements",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("achievement_id", sa.Integer(), sa.ForeignKey("achievements.id", ondelete="CASCADE"), nullable=False),
        sa.Column("awarded_at", sa.DateTime(), nullable=False),
        sa.Column("game_id", sa.String(36), sa.ForeignKey("games.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),
    )
    op.create_index("ix_user_achievements_user_id", "user_achievements", ["user_id"])
    op.create_table(
        "rate_limit_counters",
        sa.Column("key", sa.String(255), primary_key=True),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_rate_limit_counters_expires_at", "rate_limit_counters", ["expires_at"])
    op.bulk_insert(
        achievements,
        [{"code": c, "name": n, "description": d} for c, n, d in ACHIEVEMENTS],
    )


def downgrade() -> None:
    for name in (
        "rate_limit_counters",
        "user_achievements",
        "achievements",
        "password_reset_tokens",
        "sessions",
        "game_moves",
        "games",
        "guest_sessions",
        "player_profiles",
        "users",
    ):
        op.drop_table(name)
