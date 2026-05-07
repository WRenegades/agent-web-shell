def test_login_success(client, admin_user):
    resp = client.post("/api/auth/login", json={"username": "testadmin", "password": "admin123"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["username"] == "testadmin"
    assert data["role"] == "admin"
    assert "session_token" in resp.cookies


def test_login_wrong_password(client, admin_user):
    resp = client.post("/api/auth/login", json={"username": "testadmin", "password": "wrong"})
    assert resp.status_code == 401


def test_me_endpoint(client, admin_session):
    resp = client.get("/api/auth/me", cookies={"session_token": admin_session})
    assert resp.status_code == 200
    assert resp.json()["username"] == "testadmin"


def test_me_no_session(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_logout(client, admin_session):
    resp = client.post("/api/auth/logout", cookies={"session_token": admin_session})
    assert resp.status_code == 200
    resp = client.get("/api/auth/me", cookies={"session_token": admin_session})
    assert resp.status_code == 401


def test_user_cannot_access_admin(client, user_session):
    resp = client.get("/api/admin/users", cookies={"session_token": user_session})
    assert resp.status_code == 403
