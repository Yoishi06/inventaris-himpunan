"""Loan workflow tests: create, approve, reject, return."""


def _create_category_and_item(client, admin_token, code, name, quantity):
    # Try to create category; if it already exists, fetch it
    cat_resp = client.post(
        "/api/v1/categories",
        json={"name": "TestCat", "description": "x"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    if cat_resp.status_code == 201:
        category_id = cat_resp.json()["id"]
    else:
        list_resp = client.get(
            "/api/v1/categories", headers={"Authorization": f"Bearer {admin_token}"}
        )
        cats = list_resp.json()["data"]
        category_id = next(c["id"] for c in cats if c["name"] == "TestCat")

    # Try to create item; if it already exists, fetch it
    item_resp = client.post(
        "/api/v1/items",
        json={
            "category_id": category_id,
            "code": code,
            "name": name,
            "quantity": quantity,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    if item_resp.status_code == 201:
        return item_resp.json()["id"]
    else:
        list_resp = client.get(
            "/api/v1/items", headers={"Authorization": f"Bearer {admin_token}"}
        )
        items = list_resp.json()["data"]
        return next(i["id"] for i in items if i["code"] == code)


async def test_member_create_loan(client, member_token, admin_token):
    item_id = _create_category_and_item(
        client, admin_token, "LOAN001", "Kamera Pinjam", 3
    )

    from datetime import date, timedelta

    loan_date = (date.today() + timedelta(days=1)).isoformat()
    due_date = (date.today() + timedelta(days=3)).isoformat()

    resp = client.post(
        "/api/v1/loans",
        json={
            "loanDate": loan_date,
            "dueDate": due_date,
            "purpose": "Dokumentasi kegiatan",
            "items": [{"itemId": item_id, "quantity": 2}],
        },
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "PENDING"
    assert data["code"].startswith("PJ-")
    assert len(data["details"]) == 1
    assert data["details"][0]["quantity"] == 2


async def test_admin_approve_loan_decrements_stock(client, member_token, admin_token):
    item_id = _create_category_and_item(
        client, admin_token, "LOAN002", "Proyektor Pinjam", 2
    )

    from datetime import date, timedelta

    loan_date = (date.today() + timedelta(days=1)).isoformat()
    due_date = (date.today() + timedelta(days=3)).isoformat()

    create_resp = client.post(
        "/api/v1/loans",
        json={
            "loanDate": loan_date,
            "dueDate": due_date,
            "purpose": "Presentasi",
            "items": [{"itemId": item_id, "quantity": 1}],
        },
        headers={"Authorization": f"Bearer {member_token}"},
    )
    loan_id = create_resp.json()["id"]

    resp = client.patch(
        f"/api/v1/loans/{loan_id}/decision",
        json={"status": "APPROVED"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "APPROVED"

    # Verify stock decremented
    item_resp = client.get(
        f"/api/v1/items/{item_id}", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert item_resp.json()["quantity"] == 1


async def test_admin_reject_loan(client, member_token, admin_token):
    item_id = _create_category_and_item(
        client, admin_token, "LOAN003", "Speaker Pinjam", 1
    )

    from datetime import date, timedelta

    loan_date = (date.today() + timedelta(days=1)).isoformat()
    due_date = (date.today() + timedelta(days=3)).isoformat()

    create_resp = client.post(
        "/api/v1/loans",
        json={
            "loanDate": loan_date,
            "dueDate": due_date,
            "purpose": "Acara",
            "items": [{"itemId": item_id, "quantity": 1}],
        },
        headers={"Authorization": f"Bearer {member_token}"},
    )
    loan_id = create_resp.json()["id"]

    resp = client.patch(
        f"/api/v1/loans/{loan_id}/decision",
        json={"status": "REJECTED"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "REJECTED"


async def test_member_cannot_approve_loan(client, member_token, admin_token):
    item_id = _create_category_and_item(
        client, admin_token, "LOAN004", "Mic Pinjam", 1
    )

    from datetime import date, timedelta

    loan_date = (date.today() + timedelta(days=1)).isoformat()
    due_date = (date.today() + timedelta(days=3)).isoformat()

    create_resp = client.post(
        "/api/v1/loans",
        json={
            "loanDate": loan_date,
            "dueDate": due_date,
            "purpose": "Acara",
            "items": [{"itemId": item_id, "quantity": 1}],
        },
        headers={"Authorization": f"Bearer {member_token}"},
    )
    loan_id = create_resp.json()["id"]

    # Member tries to approve - should be 403
    resp = client.patch(
        f"/api/v1/loans/{loan_id}/decision",
        json={"status": "APPROVED"},
        headers={"Authorization": f"Bearer {member_token}"},
    )
    assert resp.status_code == 403


async def test_approve_insufficient_stock(client, member_token, admin_token):
    item_id = _create_category_and_item(
        client, admin_token, "LOAN005", "Stok Kurang", 1
    )

    from datetime import date, timedelta

    loan_date = (date.today() + timedelta(days=1)).isoformat()
    due_date = (date.today() + timedelta(days=3)).isoformat()

    create_resp = client.post(
        "/api/v1/loans",
        json={
            "loanDate": loan_date,
            "dueDate": due_date,
            "purpose": "Terlalu banyak",
            "items": [{"itemId": item_id, "quantity": 5}],
        },
        headers={"Authorization": f"Bearer {member_token}"},
    )
    loan_id = create_resp.json()["id"]

    resp = client.patch(
        f"/api/v1/loans/{loan_id}/decision",
        json={"status": "APPROVED"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 422
    assert "tidak mencukupi" in resp.json()["detail"]


async def test_member_sees_only_own_loans(client, member_token, admin_token):
    # Create two members
    reg_resp = client.post(
        "/api/v1/members",
        json={
            "name": "Member Dua",
            "nim": "2405551088",
            "email": "dua@example.com",
            "password": "member123",
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    # Member may already exist from a previous test — that's OK, just log in
    dua_resp = client.post(
        "/api/v1/auth/login",
        json={"identity": "2405551088", "password": "member123"},
    )
    assert dua_resp.status_code == 200
    dua_token = dua_resp.json()["token"]

    item_id = _create_category_and_item(
        client, admin_token, "LOAN006", "Barang Privat", 5
    )

    from datetime import date, timedelta

    loan_date = (date.today() + timedelta(days=1)).isoformat()
    due_date = (date.today() + timedelta(days=3)).isoformat()

    # Member 1 creates a loan
    client.post(
        "/api/v1/loans",
        json={
            "loanDate": loan_date,
            "dueDate": due_date,
            "purpose": "Punya saya",
            "items": [{"itemId": item_id, "quantity": 1}],
        },
        headers={"Authorization": f"Bearer {member_token}"},
    )
    # Member Dua creates a loan
    client.post(
        "/api/v1/loans",
        json={
            "loanDate": loan_date,
            "dueDate": due_date,
            "purpose": "Punya dua",
            "items": [{"itemId": item_id, "quantity": 1}],
        },
        headers={"Authorization": f"Bearer {dua_token}"},
    )

    # Member 1 lists loans - should only see their own
    resp = client.get(
        "/api/v1/loans", headers={"Authorization": f"Bearer {member_token}"}
    )
    assert resp.status_code == 200
    loans = resp.json()["data"]
    assert any(loan["purpose"] == "Punya saya" for loan in loans)
    assert all(loan["purpose"] != "Punya dua" for loan in loans)
