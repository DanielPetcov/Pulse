"""Apply the numbered SQL files in migrations/: python -m pulse.migrate"""

from pathlib import Path

import psycopg

from pulse.config import Config

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"

# Any constant works, as long as every migration run uses the same one.
LOCK_ID = 727001


def migrate(dsn: str, migrations_dir: Path = MIGRATIONS_DIR) -> list[str]:
    """Apply the pending migrations in order and return their file names."""
    files = sorted(migrations_dir.glob("*.sql"))
    if not files:
        raise RuntimeError(f"No migrations found in {migrations_dir}")

    newly_applied = []
    with psycopg.connect(dsn, autocommit=True) as conn:
        # Two runs at the same time wait for each other. Closing the
        # connection releases the lock.
        conn.execute("SELECT pg_advisory_lock(%(id)s)", {"id": LOCK_ID})
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                name TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        rows = conn.execute("SELECT name FROM schema_migrations").fetchall()
        applied = {name for (name,) in rows}

        for path in files:
            if path.name in applied:
                continue
            # The migration and its record succeed or fail together.
            with conn.transaction():
                conn.execute(path.read_text(encoding="utf-8"))
                conn.execute(
                    "INSERT INTO schema_migrations (name) VALUES (%(name)s)",
                    {"name": path.name},
                )
            newly_applied.append(path.name)

    return newly_applied


def main() -> None:
    if not Config.DATABASE_URL:
        raise SystemExit("DATABASE_URL is not configured")
    applied = migrate(Config.DATABASE_URL)
    if applied:
        print(f"Applied: {', '.join(applied)}")
    else:
        print("Nothing to apply, the database is up to date")


if __name__ == "__main__":
    main()
