from flask.testing import FlaskClient


def test_create_target(client: FlaskClient):
    payload = {
        "name": "Example API",
        "url": "https://example.com",
        "interval_seconds": 60,
        "enabled": True,
    }
    response = client.post("/api/targets", json=payload)

    assert response.status_code == 201
    data = response.get_json()
    assert data["id"] == 1
    assert data["name"] == "Example API"
    assert data["url"] == "https://example.com/"
    assert data["interval_seconds"] == 60
    assert data["enabled"] is True


def test_create_target_validation_error(client: FlaskClient):
    # Missing required 'url' field
    response = client.post("/api/targets", json={"name": "Broken Target"})

    assert response.status_code == 422
    assert "error" in response.get_json()


def test_get_all_targets(client: FlaskClient):
    # Seed two targets
    client.post("/api/targets", json={"name": "Site A", "url": "https://a.com"})
    client.post("/api/targets", json={"name": "Site B", "url": "https://b.com"})

    response = client.get("/api/targets")

    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 2
    assert data[0]["name"] == "Site A"
    assert data[1]["name"] == "Site B"


def test_get_single_target_and_not_found(client: FlaskClient):
    create_res = client.post(
        "/api/targets", json={"name": "Single", "url": "https://single.com"}
    )
    target_id = create_res.get_json()["id"]

    # Fetch existing
    res = client.get(f"/api/targets/{target_id}")
    assert res.status_code == 200
    assert res.get_json()["name"] == "Single"

    # Fetch non-existent
    missing_res = client.get("/api/targets/9999")
    assert missing_res.status_code == 404


def test_update_target_patch(client: FlaskClient):
    create_res = client.post(
        "/api/targets", json={"name": "Old Name", "url": "https://example.com"}
    )
    target_id = create_res.get_json()["id"]

    # Partial update (only name and enabled)
    patch_res = client.patch(
        f"/api/targets/{target_id}",
        json={"name": "New Name", "enabled": False},
    )

    assert patch_res.status_code == 200
    updated = patch_res.get_json()
    assert updated["name"] == "New Name"
    assert updated["enabled"] is False
    # Unchanged fields remain intact
    assert updated["url"] == "https://example.com/"
    assert updated["interval_seconds"] == 30


def test_delete_target(client: FlaskClient):
    create_res = client.post(
        "/api/targets", json={"name": "Temp Target", "url": "https://temp.com"}
    )
    target_id = create_res.get_json()["id"]

    del_res = client.delete(f"/api/targets/{target_id}")
    assert del_res.status_code in (200, 204)

    # Confirm it no longer exists
    get_res = client.get(f"/api/targets/{target_id}")
    assert get_res.status_code == 404
