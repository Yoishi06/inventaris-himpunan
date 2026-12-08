"""Category CRUD tests."""


async def test_list_categories_empty(client, admin_token):
    resp = client.get(
        "/api/v1/categories", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["data"] == []


async def test_create_category(client, admin_token):
    resp = client.post(
        "/api/v1/categories",
        json={"name": "Multimedia", "description": "Alat dokumentasi"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Multimedia"
    assert data["description"] == "Alat dokumentasi"


async def test_create_duplicate_category(client, admin_token):
    client.post(
        "/api/v1/categories",
        json={"name": "Multimedia", "description": "x"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    resp = client.post(
        "/api/v1/categories",
        json={"name": "Multimedia", "description": "y"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 409


async def test_update_category(client, admin_token):
    create_resp = client.post(
        "/api/v1/categories",
        json={"name": "Elektronik", "description": "Peralatan"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    cat_id = create_resp.json()["id"]

    resp = client.put(
        f"/api/v1/categories/{cat_id}",
        json={"name": "Elektronik Baru", "description": "Diperbarui"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Elektronik Baru"


async def test_delete_category(client, admin_token):
    create_resp = client.post(
        "/api/v1/categories",
        json={"name": "Hapus Saya", "description": "tmp"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    cat_id = create_resp.json()["id"]

    resp = client.delete(
        f"/api/v1/categories/{cat_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 204


async def test_member_can_access_categories(client, member_token):
    """Member dapat melihat daftar kategori (read-only)."""
    resp = client.get(
        "/api/v1/categories", headers={"Authorization": f"Bearer {member_token}"}
    )
    assert resp.status_code == 200
    assert "data" in resp.json()


async def test_no_token_categories(client):
    resp = client.get("/api/v1/categories")
    assert resp.status_code == 401
