"""Health and root endpoint tests."""


def test_health(client):
    resp = client.get("/up")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_root(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "HMTI Inventory API" in resp.json()["message"]
