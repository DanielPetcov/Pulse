import psycopg
from psycopg.rows import dict_row

from .checker import CheckResult


class WorkerRepository:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def get_enabled_targets(self) -> list[dict]:
        """Enabled targets. "due" means never checked, or an interval ago."""
        with self._conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT
                    t.id,
                    t.name,
                    t.url,
                    last.checked_at IS NULL
                        OR last.checked_at
                            <= NOW() - make_interval(secs => t.interval_seconds)
                        AS due
                FROM targets t
                LEFT JOIN LATERAL (
                    SELECT checked_at
                    FROM check_results
                    WHERE target_id = t.id
                    ORDER BY checked_at DESC
                    LIMIT 1
                ) last ON TRUE
                WHERE t.enabled
                ORDER BY t.id
                """
            )
            return cur.fetchall()

    def save_results(self, results: list[tuple[int, CheckResult]]) -> None:
        # Selecting from targets skips a target that was deleted while it was
        # being checked, instead of failing the whole batch on the foreign key.
        with self._conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO check_results
                    (target_id, checked_at, ok, status_code, latency_ms, error)
                SELECT id, %(checked_at)s, %(ok)s, %(status_code)s::int,
                       %(latency_ms)s::int, %(error)s::text
                FROM targets
                WHERE id = %(target_id)s
                FOR KEY SHARE
                """,
                [
                    {
                        "target_id": target_id,
                        "checked_at": result.checked_at,
                        "ok": result.ok,
                        "status_code": result.status_code,
                        "latency_ms": result.latency_ms,
                        "error": result.error,
                    }
                    for target_id, result in results
                ],
            )
