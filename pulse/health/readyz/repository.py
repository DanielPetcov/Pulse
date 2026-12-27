import psycopg
from psycopg.rows import dict_row


class ReadyzRepository:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def get_one(self) -> dict | None:
        with self._conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT 1
                FROM targets
                """
            )
            return cur.fetchone()
