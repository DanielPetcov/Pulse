from datetime import timedelta

import psycopg
from psycopg.rows import dict_row


class CheckRepository:
    def __init__(self, conn: psycopg.Connection) -> None:
        self._conn = conn

    def get_stats(self, window: timedelta, target_id: int | None = None) -> list[dict]:
        """Stats for one target, or for all of them when target_id is None.

        LEFT JOINs keep targets that have no checks yet. The last check comes
        from its own subquery, because it can be older than the window.
        """
        with self._conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT
                    t.id AS target_id,
                    COUNT(c.id) AS checks,
                    ROUND(100 * AVG(c.ok::int), 2) AS uptime_percent,
                    ROUND(AVG(c.latency_ms))::int AS avg_latency_ms,
                    ROUND(
                        PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY c.latency_ms)
                    )::int AS p95_latency_ms,
                    last.ok AS last_ok,
                    last.status_code AS last_status_code,
                    last.error AS last_error,
                    last.checked_at AS last_checked_at
                FROM targets t
                LEFT JOIN check_results c
                    ON c.target_id = t.id
                    AND c.checked_at >= NOW() - %(window)s
                LEFT JOIN LATERAL (
                    SELECT ok, status_code, error, checked_at
                    FROM check_results
                    WHERE target_id = t.id
                    ORDER BY checked_at DESC
                    LIMIT 1
                ) last ON TRUE
                WHERE %(target_id)s::bigint IS NULL OR t.id = %(target_id)s
                GROUP BY
                    t.id, last.ok, last.status_code, last.error, last.checked_at
                ORDER BY t.id
                """,
                {"window": window, "target_id": target_id},
            )
            return cur.fetchall()

    def get_recent(self, target_id: int, limit: int) -> list[dict]:
        with self._conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT checked_at, ok, status_code, latency_ms, error
                FROM check_results
                WHERE target_id = %(target_id)s
                ORDER BY checked_at DESC
                LIMIT %(limit)s
                """,
                {"target_id": target_id, "limit": limit},
            )
            return cur.fetchall()
