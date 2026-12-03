"""player_id can never change (database trigger)

Revision ID: 0003_player_id_trigger
Revises: 0002_game_deadline
Create Date: 2026-12-03
"""
from alembic import op

from app import dbtriggers

revision = "0003_player_id_trigger"
down_revision = "0002_game_deadline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    dbtriggers.install(op.get_bind())


def downgrade() -> None:
    dbtriggers.remove(op.get_bind())
