"""Authentication tests."""


async def test_login_admin(client, admin_user):
    resp = client.post(
        "/api/v1/auth/login",
        json={"identity": "admin", "password": "admin123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "token" in data
    assert data["user"]["role"] == "admin"
    assert data["user"]["nim"] == "admin"


async def test_login_member(client, member_user):
    resp = client.post(
        "/api/v1/auth/login",
        json={"identity": "2405551038", "password": "member123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["user"]["role"] == "member"


async def test_login_wrong_password(client, admin_user):
    resp = client.post(
        "/api/v1/auth/login",
        json={"identity": "admin", "password": "wrong"},
    )
    assert resp.status_code == 422


async def test_login_nonexistent_user(client):
    resp = client.post(
        "/api/v1/auth/login",
        json={"identity": "noone", "password": "whatever"},
    )
    assert resp.status_code == 422


async def test_me(client, admin_token):
    resp = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["user"]["role"] == "admin"


async def test_me_invalid_token(client):
    resp = client.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer invalid.token.here"}
    )
    assert resp.status_code == 401


async def test_logout(client, admin_token):
    resp = client.post(
        "/api/v1/auth/logout", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["message"] == "Berhasil keluar."


async def test_register_member(client, admin_token):
    resp = client.post(
        "/api/v1/members",
        json={
            "name": "New Member",
            "nim": "2405551099",
            "email": "new@example.com",
            "password": "member123",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201
    assert resp.json()["nim"] == "2405551099"


async def test_register_duplicate_nim(client, admin_token, member_user):
    resp = client.post(
        "/api/v1/members",
        json={
            "name": "Dup",
            "nim": "2405551038",
            "email": "dup@example.com",
            "password": "member123",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 409
