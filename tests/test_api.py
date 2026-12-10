import itertools

_counter = itertools.count(1)


def _unique(prefix: str = "Item") -> str:
    return f"{prefix} {next(_counter)}"


def _create(client, admin, **over):
    body = {"name": _unique(), "description": "d", "price": 10.5, "quantity": 3, **over}
    r = client.post("/api/products", json=body, headers=admin)
    assert r.status_code == 201, r.text
    return r.json()


# ---- health / auth -------------------------------------------------------------------------------------------------

def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_login_admin_and_user(client):
    a = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "Admin@123"})
    assert a.status_code == 200 and a.json()["user"]["role"] == "ADMIN" and a.json()["token_type"] == "bearer"
    u = client.post("/api/auth/login", json={"email": "user@example.com", "password": "User@123"})
    assert u.status_code == 200 and u.json()["user"]["role"] == "USER"


def test_login_email_is_case_insensitive(client):
    r = client.post("/api/auth/login", json={"email": "  ADMIN@Example.com ", "password": "Admin@123"})
    assert r.status_code == 200


def test_login_rejects_wrong_password_and_unknown_email_with_the_same_message(client):
    bad = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "nope"})
    unknown = client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "Admin@123"})
    assert bad.status_code == unknown.status_code == 401
    assert bad.json()["detail"] == unknown.json()["detail"] == "Invalid email or password"


def test_login_requires_both_fields(client):
    assert client.post("/api/auth/login", json={"email": "admin@example.com"}).status_code == 422
    assert client.post("/api/auth/login", json={"email": "admin@example.com", "password": ""}).status_code == 422


def test_me(client, admin, user):
    assert client.get("/api/auth/me", headers=admin).json()["email"] == "admin@example.com"
    assert client.get("/api/auth/me", headers=user).json()["role"] == "USER"
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-token"}).status_code == 401


# ---- read ----------------------------------------------------------------------------------------------------------

def test_list_requires_a_token(client):
    assert client.get("/api/products").status_code == 401


def test_both_roles_can_read(client, admin, user):
    for headers in (admin, user):
        r = client.get("/api/products", headers=headers)
        assert r.status_code == 200 and len(r.json()) >= 3


def test_search_filters_by_part_of_the_name(client, admin):
    r = client.get("/api/products", params={"search": "mouse"}, headers=admin)
    assert r.status_code == 200 and [p["name"] for p in r.json()] == ["Wireless Mouse"]
    assert client.get("/api/products", params={"search": "zzz-no-match"}, headers=admin).json() == []


def test_get_one_and_404(client, admin):
    product = _create(client, admin)
    assert client.get(f"/api/products/{product['id']}", headers=admin).json()["name"] == product["name"]
    assert client.get("/api/products/999999", headers=admin).status_code == 404


# ---- create --------------------------------------------------------------------------------------------------------

def test_admin_can_create(client, admin):
    p = _create(client, admin, name="  Padded Name  ", price=0, quantity=0)
    assert p["name"] == "Padded Name" and p["price"] == 0 and p["quantity"] == 0 and p["id"] > 0


def test_user_cannot_create_and_anonymous_gets_401(client, user):
    body = {"name": _unique(), "price": 1, "quantity": 1}
    r = client.post("/api/products", json=body, headers=user)
    assert r.status_code == 403 and r.json()["detail"] == "Admin role required"
    assert client.post("/api/products", json=body).status_code == 401


def test_duplicate_name_is_a_409_ignoring_case(client, admin):
    p = _create(client, admin)
    r = client.post("/api/products", json={"name": p["name"].upper(), "price": 1, "quantity": 1}, headers=admin)
    assert r.status_code == 409 and "already exists" in r.json()["detail"]


def test_create_validation(client, admin):
    base = {"name": _unique(), "price": 1, "quantity": 1}
    for bad in ({"name": ""}, {"name": "   "}, {"name": "x" * 101}, {"price": -1}, {"quantity": -1},
                {"quantity": 1.5}, {"price": "abc"}, {"description": "d" * 501}):
        r = client.post("/api/products", json={**base, **bad}, headers=admin)
        assert r.status_code == 422, (bad, r.text)
    assert client.post("/api/products", json={"price": 1, "quantity": 1}, headers=admin).status_code == 422


# ---- update --------------------------------------------------------------------------------------------------------

def test_admin_can_update(client, admin):
    p = _create(client, admin)
    new = {"name": _unique("Renamed"), "description": "changed", "price": 99.9, "quantity": 7}
    r = client.put(f"/api/products/{p['id']}", json=new, headers=admin)
    assert r.status_code == 200 and r.json()["name"] == new["name"] and r.json()["price"] == 99.9
    assert client.get(f"/api/products/{p['id']}", headers=admin).json()["quantity"] == 7


def test_update_can_keep_its_own_name_but_not_take_anothers(client, admin):
    a, b = _create(client, admin), _create(client, admin)
    keep = {"name": a["name"], "price": 2, "quantity": 2}
    assert client.put(f"/api/products/{a['id']}", json=keep, headers=admin).status_code == 200
    clash = client.put(f"/api/products/{b['id']}", json={**keep, "name": a["name"]}, headers=admin)
    assert clash.status_code == 409


def test_update_permissions_and_404(client, admin, user):
    p = _create(client, admin)
    body = {"name": _unique(), "price": 1, "quantity": 1}
    assert client.put(f"/api/products/{p['id']}", json=body, headers=user).status_code == 403
    assert client.put(f"/api/products/{p['id']}", json=body).status_code == 401
    assert client.put("/api/products/999999", json=body, headers=admin).status_code == 404


# ---- delete --------------------------------------------------------------------------------------------------------

def test_admin_can_delete_and_it_is_gone(client, admin):
    p = _create(client, admin)
    assert client.delete(f"/api/products/{p['id']}", headers=admin).status_code == 204
    assert client.get(f"/api/products/{p['id']}", headers=admin).status_code == 404
    assert client.delete(f"/api/products/{p['id']}", headers=admin).status_code == 404


def test_user_cannot_delete(client, admin, user):
    p = _create(client, admin)
    assert client.delete(f"/api/products/{p['id']}", headers=user).status_code == 403
    assert client.delete(f"/api/products/{p['id']}").status_code == 401
    assert client.get(f"/api/products/{p['id']}", headers=admin).status_code == 200
