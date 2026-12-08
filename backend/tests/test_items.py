"""Item CRUD tests."""


def _get_or_create_category(client, admin_token, name, description):
    """Get existing category or create a new one, returning its id."""
    resp = client.post(
        "/api/v1/categories",
        json={"name": name, "description": description},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    if resp.status_code == 201:
        return resp.json()["id"]
    # Already exists — look it up
    list_resp = client.get(
        "/api/v1/categories", headers={"Authorization": f"Bearer {admin_token}"}
    )
    cats = list_resp.json()["data"]
    return next(c["id"] for c in cats if c["name"] == name)


async def test_create_item(client, admin_token):
    category_id = _get_or_create_category(
        client, admin_token, "Multimedia", "Alat dokumentasi"
    )

    resp = client.post(
        "/api/v1/items",
        json={
            "category_id": category_id,
            "code": "INV001",
            "name": "Kamera",
            "quantity": 2,
            "condition": "Baik",
            "location": "Ruang Multimedia",
            "description": "Kamera untuk dokumentasi",
            "emoji": "📷",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["code"] == "INV001"
    assert data["name"] == "Kamera"
    assert data["quantity"] == 2


async def test_list_items(client, admin_token):
    resp = client.get(
        "/api/v1/items", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 200
    assert "data" in resp.json()


async def test_get_item(client, admin_token):
    category_id = _get_or_create_category(
        client, admin_token, "Elektronik", "Peralatan"
    )

    item_resp = client.post(
        "/api/v1/items",
        json={
            "category_id": category_id,
            "code": "INV002",
            "name": "Tripod",
            "quantity": 4,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert item_resp.status_code == 201
    item_id = item_resp.json()["id"]

    resp = client.get(
        f"/api/v1/items/{item_id}", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["code"] == "INV002"


async def test_update_item(client, admin_token):
    category_id = _get_or_create_category(
        client, admin_token, "Perlengkapan", "Perlengkapan"
    )

    item_resp = client.post(
        "/api/v1/items",
        json={
            "category_id": category_id,
            "code": "INV003",
            "name": "Meja",
            "quantity": 8,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert item_resp.status_code == 201
    item_id = item_resp.json()["id"]

    resp = client.put(
        f"/api/v1/items/{item_id}",
        json={
            "category_id": category_id,
            "code": "INV003-UPD",
            "name": "Meja Lipat",
            "quantity": 10,
            "condition": "Baik",
            "location": "Gudang",
            "emoji": "🪑",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Meja Lipat"
    assert resp.json()["quantity"] == 10


async def test_delete_item(client, admin_token):
    category_id = _get_or_create_category(
        client, admin_token, "TmpCat", "tmp"
    )

    item_resp = client.post(
        "/api/v1/items",
        json={
            "category_id": category_id,
            "code": "INVDEL",
            "name": "Delete Me",
            "quantity": 1,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert item_resp.status_code == 201
    item_id = item_resp.json()["id"]

    resp = client.delete(
        f"/api/v1/items/{item_id}", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 204


async def test_member_can_access_items(client, member_token):
    """Member dapat melihat daftar inventaris (read-only)."""
    resp = client.get(
        "/api/v1/items", headers={"Authorization": f"Bearer {member_token}"}
    )
    assert resp.status_code == 200
    assert "data" in resp.json()
