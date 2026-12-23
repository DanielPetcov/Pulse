import psycopg
from psycopg.rows import dict_row


class TargetRepository:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def get_active(self) -> list[dict]:
        with self._conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT id, name, url, interval_seconds, enabled
                FROM targets
                WHERE enabled = %(enabled)s
                """,
                {"enabled": True},
            )
            return cur.fetchall()

    def get_one_active(self, target_id: int) -> dict | None:
        with self._conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT id, name, url, interval_seconds, enabled
                FROM targets
                WHERE enabled = %(enabled)s AND id = %(id)s
                """,
                {"enabled": True, "id": target_id},
            )
            return cur.fetchone()

    def create(
        self,
        name: str,
        url: str,
        interval_seconds: int | None = None,
        enabled: bool | None = None,
    ) -> dict:
        with self._conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                INSERT INTO targets (name, url, interval_seconds, enabled)
                VALUES (
                    %(name)s,
                    %(url)s,
                    COALESCE(%(interval_seconds)s, 30),
                    COALESCE(%(enabled)s, TRUE)
                )
                RETURNING id, name, url, interval_seconds, enabled
                """,
                {
                    "name": name,
                    "url": url,
                    "interval_seconds": interval_seconds,
                    "enabled": enabled,
                },
            )
            row = cur.fetchone()
            assert row is not None
            return row

    def update(
        self,
        target_id: int,
        name: str | None = None,
        interval_seconds: int | None = None,
        enabled: bool | None = None,
    ) -> dict | None:
        with self._conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                UPDATE targets
                SET name = COALESCE(%(name)s, name),
                    interval_seconds = COALESCE(%(interval_seconds)s, interval_seconds),
                    enabled = COALESCE(%(enabled)s, enabled)
                WHERE id = %(id)s
                RETURNING id, name, url, interval_seconds, enabled
                """,
                {
                    "id": target_id,
                    "name": name,
                    "interval_seconds": interval_seconds,
                    "enabled": enabled,
                },
            )
            return cur.fetchone()


    def delete(self, target_id: int) -> dict | None:
        with self._conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                DELETE FROM targets
                WHERE id = %(id)s
                RETURNING id, name, url, interval_seconds, enabled
                """,
                {"id": target_id},
            )
            return cur.fetchone()
