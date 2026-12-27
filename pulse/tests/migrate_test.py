import psycopg
import pytest

from pulse.config import TestingConfig
from pulse.migrate import migrate


def test_running_migrations_again_does_nothing():
    # conftest.py already applied them
    assert migrate(TestingConfig.DATABASE_URL) == []


def test_failed_migration_is_rolled_back_and_not_recorded(tmp_path):
    (tmp_path / "900_broken.sql").write_text(
        "CREATE TABLE half_done (id INT); SELECT * FROM missing_table;"
    )

    with pytest.raises(psycopg.errors.UndefinedTable):
        migrate(TestingConfig.DATABASE_URL, tmp_path)

    with psycopg.connect(TestingConfig.DATABASE_URL) as conn:
        table = conn.execute("SELECT to_regclass('half_done')").fetchone()
        record = conn.execute(
            "SELECT 1 FROM schema_migrations WHERE name = '900_broken.sql'"
        ).fetchone()
    assert table == (None,)
    assert record is None
