"""Member management tests."""


async def test_list_members(client, admin_token, member_user):
    resp = client.get(
        "/api/v1/members", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 200
    members = resp.json()["data"]
    assert any(m["nim"] == "2405551038" for m in members)


async def test_create_member(client, admin_token):
    resp = client.post(
        "/api/v1/members",
        json={
            "name": "Baru",
            "nim": "2405551077",
            "email": "baru@example.com",
            "password": "member123",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201
    assert resp.json()["nim"] == "2405551077"


async def test_update_member(client, admin_token, member_user):
    resp = client.put(
        f"/api/v1/members/{member_user.id}",
        json={
            "name": "Diubah",
            "nim": "2405551038",
            "email": "member@example.com",
            "status": "Aktif",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Diubah"


async def test_delete_member(client, admin_token):
    # Create a member without loans
    create_resp = client.post(
        "/api/v1/members",
        json={
            "name": "Hapus",
            "nim": "2405551066",
            "email": "hapus@example.com",
            "password": "member123",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    member_id = create_resp.json()["id"]

    resp = client.delete(
        f"/api/v1/members/{member_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 204


async def test_member_cannot_access_member_endpoint(client, member_token):
    resp = client.get(
        "/api/v1/members", headers={"Authorization": f"Bearer {member_token}"}
    )
    assert resp.status_code == 403
