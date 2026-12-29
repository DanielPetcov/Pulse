from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest

from pulse.worker import __main__ as worker
from pulse.worker.checker import CheckResult
from pulse.worker.repository import WorkerRepository


@pytest.fixture
def pool(app):
    return app.extensions["db_pool"]


def add_target(pool, url, enabled=True, checked_seconds_ago=None):
    with pool.connection() as conn:
        (target_id,) = conn.execute(
            "INSERT INTO targets (name, url, enabled) VALUES ('t', %s, %s)"
            " RETURNING id",
            (url, enabled),
        ).fetchone()
        if checked_seconds_ago is not None:
            checked_at = datetime.now(UTC) - timedelta(seconds=checked_seconds_ago)
            conn.execute(
                "INSERT INTO check_results (target_id, checked_at, ok)"
                " VALUES (%s, %s, TRUE)",
                (target_id, checked_at),
            )
    return target_id


def test_enabled_targets_and_which_are_due(pool):
    never_checked = add_target(pool, "https://new.test")
    overdue = add_target(pool, "https://old.test", checked_seconds_ago=31)
    recent = add_target(pool, "https://recent.test", checked_seconds_ago=20)
    add_target(pool, "https://off.test", enabled=False)

    with pool.connection() as conn:
        targets = WorkerRepository(conn).get_enabled_targets()

    assert [(target["id"], target["due"]) for target in targets] == [
        (never_checked, True),
        (overdue, True),
        (recent, False),
    ]


def test_run_once_saves_results_and_skips_deleted_targets(pool, monkeypatch):
    up = add_target(pool, "https://up.test")
    down = add_target(pool, "https://down.test")
    deleted = add_target(pool, "https://deleted.test")

    def fake_check(client, url):
        now = datetime.now(UTC)
        if "up" in url:
            return CheckResult(now, ok=True, status_code=200, latency_ms=12)
        if "deleted" in url:
            with pool.connection() as conn:
                conn.execute("DELETE FROM targets WHERE id = %s", (deleted,))
        return CheckResult(now, ok=False, error="timeout")

    monkeypatch.setattr(worker, "check", fake_check)

    with ThreadPoolExecutor(max_workers=3) as executor:
        assert worker.run_once(pool, executor, client=None) == 3
        assert worker.run_once(pool, executor, client=None) == 0

    with pool.connection() as conn:
        rows = conn.execute(
            "SELECT target_id, ok, status_code, latency_ms, error"
            " FROM check_results ORDER BY target_id"
        ).fetchall()
    assert rows == [
        (up, True, 200, 12, None),
        (down, False, None, None, "timeout"),
    ]
