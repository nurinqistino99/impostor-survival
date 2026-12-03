"""countdown timer: games.deadline_at

Revision ID: 0002_game_deadline
Revises: 0001_initial
Create Date: 2026-12-03
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_game_deadline"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("games", sa.Column("deadline_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("games") as batch:
        batch.drop_column("deadline_at")