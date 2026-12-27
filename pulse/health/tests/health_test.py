from flask.testing import FlaskClient
from psycopg_pool import PoolTimeout

from pulse.health.readyz import service


def test_healthz(client: FlaskClient):
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_readyz_with_database_up(client: FlaskClient):
    response = client.get("/readyz")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ready"}


def test_database_down_fails_readiness_but_not_liveness(
    client: FlaskClient, monkeypatch
):
    def unavailable(timeout=None):
        raise PoolTimeout("no connection")

    monkeypatch.setattr(service, "get_db", unavailable)

    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.get_json() == {"status": "unavailable"}
    assert client.get("/healthz").status_code == 200
