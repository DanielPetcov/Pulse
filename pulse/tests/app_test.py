from flask import Flask
from flask.testing import FlaskClient

from pulse.target import service


def test_unknown_route_returns_json(client: FlaskClient):
    response = client.get("/api/nope")

    assert response.status_code == 404
    assert response.get_json() == {"error": "Not Found"}


def test_wrong_method_returns_json(client: FlaskClient):
    response = client.put("/api/targets")

    assert response.status_code == 405
    assert response.get_json() == {"error": "Method Not Allowed"}


def test_unhandled_error_returns_json_without_details(
    app: Flask, client: FlaskClient, monkeypatch
):
    def crash():
        raise RuntimeError("secret internals")

    monkeypatch.setattr(service, "get_targets", crash)
    # TESTING re-raises exceptions by default; behave like production here.
    app.config["PROPAGATE_EXCEPTIONS"] = False

    response = client.get("/api/targets")
    assert response.status_code == 500
    assert response.get_json() == {"error": "Internal Server Error"}


def test_static_files_are_served(client: FlaskClient):
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/main.js").status_code == 200
