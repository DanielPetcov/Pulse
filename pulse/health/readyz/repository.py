import psycopg


class ReadyzRepository:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def ping(self) -> None:
        self._conn.execute("SELECT 1")
