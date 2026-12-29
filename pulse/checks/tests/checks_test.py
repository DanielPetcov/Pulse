from datetime import UTC, datetime, timedelta

import pytest
from flask.testing import FlaskClient


@pytest.fixture
def add_target(client: FlaskClient):
    def add(name: str) -> int:
        payload = {"name": name, "url": f"https://{name}.test"}
        return client.post("/api/targets", json=payload).get_json()["id"]

    return add


@pytest.fixture
def add_check(app):
    def add(target_id, minutes_ago, ok=True, status=200, latency=100, error=None):
        checked_at = datetime.now(UTC) - timedelta(minutes=minutes_ago)
        with app.extensions["db_pool"].connection() as conn:
            conn.execute(
                "INSERT INTO check_results"
                " (target_id, checked_at, ok, status_code, latency_ms, error)"
                " VALUES (%s, %s, %s, %s, %s, %s)",
                (target_id, checked_at, ok, status, latency, error),
            )

    return add


def test_stats(client: FlaskClient, add_target, add_check):
    target_id = add_target("site")
    add_check(target_id, 1, ok=False, status=None, latency=None, error="timeout")
    for minutes, latency in [(2, 100), (3, 200), (4, 300)]:
        add_check(target_id, minutes, latency=latency)

    stats = client.get(f"/api/targets/{target_id}/stats").get_json()

    assert stats.pop("last_checked_at") is not None
    assert stats == {
        "target_id": target_id,
        "checks": 4,
        "uptime_percent": 75.0,
        "avg_latency_ms": 200,  # the timeout has no latency, so it is left out
        "p95_latency_ms": 290,
        "last_ok": False,
        "last_status_code": None,
        "last_error": "timeout",
    }


def test_window_limits_the_checks_but_not_the_last_status(
    client: FlaskClient, add_target, add_check
):
    target_id = add_target("site")
    add_check(target_id, 120, ok=False, status=500)
    url = f"/api/targets/{target_id}/stats"

    day = client.get(url).get_json()
    hour = client.get(f"{url}?window=1h").get_json()

    assert (day["checks"], day["uptime_percent"]) == (1, 0.0)
    assert (hour["checks"], hour["uptime_percent"]) == (0, None)
    assert hour["last_status_code"] == 500


def test_stats_of_all_targets_are_not_mixed_up(
    client: FlaskClient, add_target, add_check
):
    up, down, new = add_target("up"), add_target("down"), add_target("new")
    add_check(up, 1)
    add_check(up, 2)
    add_check(down, 1, ok=False, status=503)

    stats = client.get("/api/targets/stats").get_json()

    summary = [(s["target_id"], s["checks"], s["uptime_percent"]) for s in stats]
    assert summary == [(up, 2, 100.0), (down, 1, 0.0), (new, 0, None)]


def test_recent_checks_are_newest_first_and_limited(
    client: FlaskClient, add_target, add_check
):
    target_id = add_target("site")
    for minutes in (3, 1, 2):
        add_check(target_id, minutes, latency=minutes)

    checks = client.get(f"/api/targets/{target_id}/checks?limit=2").get_json()

    assert [check["latency_ms"] for check in checks] == [1, 2]


@pytest.mark.parametrize(
    ("path", "status"),
    [
        ("/api/targets/99/stats", 404),
        ("/api/targets/99/checks", 404),
        ("/api/targets/1/stats?window=1y", 422),
        ("/api/targets/stats?window=1y", 422),
        ("/api/targets/1/checks?limit=0", 422),
        ("/api/targets/1/checks?limit=501", 422),
        ("/api/targets/1/checks?limit=abc", 422),
    ],
)
def test_errors(client: FlaskClient, path, status):
    assert client.get(path).status_code == status
