from flask.testing import FlaskClient
from prometheus_client import REGISTRY


def count(method, endpoint, status) -> float:
    labels = {"method": method, "endpoint": endpoint, "status": str(status)}
    return REGISTRY.get_sample_value("pulse_http_requests_total", labels) or 0


def test_requests_are_counted_by_route_not_by_path(client: FlaskClient):
    route = "/api/targets/<int:target_id>"
    before = count("GET", route, 404)

    client.get("/api/targets/1")
    client.get("/api/targets/2")

    assert count("GET", route, 404) == before + 2


def test_unknown_paths_share_one_label(client: FlaskClient):
    before = count("other", "unmatched", 404)

    client.get("/random-1")
    client.get("/random-2")

    assert count("other", "unmatched", 404) == before + 2


def test_metrics_endpoint(client: FlaskClient):
    client.get("/healthz")

    response = client.get("/metrics")

    assert response.status_code == 200
    assert "text/plain" in response.content_type
    assert 'pulse_http_requests_total{endpoint="/healthz"' in response.text
