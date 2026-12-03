"""Database-level guard: a Player ID (IMP-######) can never change."""
from __future__ import annotations

from typing import Any

SQLITE_CREATE = """
CREATE TRIGGER IF NOT EXISTS trg_player_id_permanent
BEFORE UPDATE OF player_id ON player_profiles
FOR EACH ROW WHEN NEW.player_id <> OLD.player_id
BEGIN
    SELECT RAISE(ABORT, 'player_id is permanent');
END
"""

POSTGRES_CREATE = [
    """
    CREATE OR REPLACE FUNCTION player_id_permanent() RETURNS trigger AS $$
    BEGIN
        IF NEW.player_id <> OLD.player_id THEN
            RAISE EXCEPTION 'player_id is permanent';
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql
    """,
    "DROP TRIGGER IF EXISTS trg_player_id_permanent ON player_profiles",
    """
    CREATE TRIGGER trg_player_id_permanent
    BEFORE UPDATE OF player_id ON player_profiles
    FOR EACH ROW EXECUTE FUNCTION player_id_permanent()
    """,
]


def install(connection: Any) -> None:
    dialect = connection.dialect.name
    if dialect == "sqlite":
        connection.exec_driver_sql(SQLITE_CREATE)
    elif dialect == "postgresql":
        for statement in POSTGRES_CREATE:
            connection.exec_driver_sql(statement)


def remove(connection: Any) -> None:
    dialect = connection.dialect.name
    if dialect == "sqlite":
        connection.exec_driver_sql("DROP TRIGGER IF EXISTS trg_player_id_permanent")
    elif dialect == "postgresql":
        connection.exec_driver_sql("DROP TRIGGER IF EXISTS trg_player_id_permanent ON player_profiles")
        connection.exec_driver_sql("DROP FUNCTION IF EXISTS player_id_permanent()")
