import re

NUMBER = "/subscribers/1"


def test_login_and_password_reset(client, login, capsys):
    headers = login("a@example.com")
    assert client.get("/auth/me", headers=headers).json()["role"] == "user"
    wrong = {"email": "a@example.com", "password": "wrongpassword"}
    assert client.post("/auth/login", json=wrong).status_code == 401

    client.post("/auth/forgot-password", json={"email": "a@example.com"})
    code = re.search(r"code for \S+: (\S+)", capsys.readouterr().out).group(1)
    reset = {"code": code, "new_password": "newpassword1"}
    assert client.post("/auth/reset-password", json=reset).status_code == 200
    # A code works only once.
    assert client.post("/auth/reset-password", json=reset).status_code == 400


def test_bad_token_is_rejected(client):
    headers = {"Authorization": "Bearer fake"}
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_too_many_logins_are_blocked(client):
    body = {"email": "a@example.com", "password": "password123"}
    codes = [client.post("/auth/login", json=body).status_code for _ in range(6)]
    assert codes[-1] == 429


def test_only_admin_changes_plans(client, shop):
    response = client.post("/plans", json=shop["plan"], headers=shop["user"])
    assert response.status_code == 403


def test_plan_search_edit_and_delete(client, shop):
    assert client.get("/plans?search=kerala&max_price=200&circle_id=1").json()["total"] == 1
    assert client.get("/plans/1").status_code == 200
    assert client.get("/circles").json()[0]["name"] == "Kerala"
    assert client.get("/circles/1").status_code == 200
    admin = shop["admin"]
    assert client.put("/circles/1", json={"name": "Goa"}, headers=admin).status_code == 200
    changed = {**shop["plan"], "price": 249}
    assert client.put("/plans/1", json=changed, headers=admin).status_code == 200
    # A circle that is in use cannot be deleted.
    assert client.delete("/circles/1", headers=admin).status_code == 409
    assert client.post("/circles", json={"name": "Goa"}, headers=admin).status_code == 409
    assert client.get("/plans/99").status_code == 404


def test_delete_unused_items(client, login):
    admin = login("admin@example.com", "admin")
    client.post("/circles", json={"name": "Kerala"}, headers=admin)
    plan = {"circle_id": 1, "name": "Temp", "price": 10, "data_mb": 1, "validity_days": 1}
    client.post("/plans", json=plan, headers=admin)
    assert client.delete("/plans/1", headers=admin).status_code == 204
    assert client.delete("/circles/1", headers=admin).status_code == 204


def test_user_sees_only_own_number(client, shop, login):
    other = login("other@example.com")
    assert client.get(NUMBER, headers=shop["user"]).status_code == 200
    assert client.get(NUMBER, headers=other).status_code == 404
    assert client.get("/subscribers", headers=other).status_code == 403
    found = client.get("/subscribers?phone=0001&status=active&circle_id=1", headers=shop["admin"])
    assert len(found.json()) == 1


def test_recharge(client, shop):
    user = shop["user"]
    response = client.post(f"{NUMBER}/recharges", json={"plan_id": 1}, headers=user)
    assert response.json()["amount"] == "199.00"
    assert len(client.get(f"{NUMBER}/recharges", headers=user).json()) == 1
    assert len(client.get(f"{NUMBER}/plan-changes", headers=user).json()) == 1


def test_ported_out_number_cannot_recharge(client, shop):
    body = {**shop["number"], "status": "ported_out"}
    client.put(NUMBER, json=body, headers=shop["admin"])
    response = client.post(f"{NUMBER}/recharges", json={"plan_id": 1}, headers=shop["user"])
    assert response.status_code == 409


def test_usage_is_saved_in_mb(client, shop):
    for amount, unit in ((1.5, "GB"), (500, "MB")):
        body = {"used_on": "2026-12-01", "amount": amount, "unit": unit}
        client.post(f"{NUMBER}/usage", json=body, headers=shop["admin"])
    assert client.get(f"{NUMBER}/usage", headers=shop["user"]).json()["total_mb"] == 2036


def test_duplicate_complaint(client, shop):
    admin, user = shop["admin"], shop["user"]
    body = {"category": "network", "description": "No signal at home"}
    first = client.post(f"{NUMBER}/complaints", json=body, headers=user).json()
    call = {**body, "source": "call_centre"}
    second = client.post(f"{NUMBER}/complaints", json=call, headers=admin).json()
    assert second["duplicate_of"] == first["id"]
    assert len(client.get(f"{NUMBER}/complaints", headers=user).json()) == 2
    done = client.patch("/complaints/1", json={"status": "resolved"}, headers=admin)
    assert done.status_code == 200
    assert len(client.get("/complaints?status=open", headers=admin).json()) == 1