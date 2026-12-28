import pytest
from flask import Flask
from flask.testing import FlaskClient

PAYLOAD = {"name": "Site", "url": "https://example.com"}


@pytest.mark.parametrize(
    "header", [None, "Bearer wrong", "Bearer ", "test-token", "Basic test-token"]
)
def test_writes_need_the_token(anonymous_client: FlaskClient, header):
    headers = {"Authorization": header} if header else {}

    for method, path in [
        ("POST", "/api/targets"),
        ("PATCH", "/api/targets/1"),
        ("DELETE", "/api/targets/1"),
    ]:
        response = anonymous_client.open(
            path, method=method, json=PAYLOAD, headers=headers
        )
        assert response.status_code == 401
    assert anonymous_client.get("/api/targets").get_json() == []


def test_write_with_token(anonymous_client: FlaskClient):
    response = anonymous_client.post(
        "/api/targets", json=PAYLOAD, headers={"Authorization": "Bearer test-token"}
    )

    assert response.status_code == 201


def test_writes_are_refused_when_no_token_is_configured(
    app: Flask, client: FlaskClient
):
    app.config["API_TOKEN"] = None

    assert client.post("/api/targets", json=PAYLOAD).status_code == 503
    assert client.get("/api/targets").status_code == 200
