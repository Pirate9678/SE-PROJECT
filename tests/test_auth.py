from tests.conftest import register_and_login


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_and_login(client):
    response = client.post(
        "/auth/register",
        json={
            "name": "Akshit Chauhan",
            "email": "akshit@example.com",
            "password": "strong-password",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "akshit@example.com"
    assert "password" not in body
    assert "hashed_password" not in body

    response = client.post(
        "/auth/login",
        json={"email": "akshit@example.com", "password": "strong-password"},
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_register_duplicate_email_rejected(client):
    payload = {
        "name": "Akshit Chauhan",
        "email": "akshit@example.com",
        "password": "strong-password",
    }
    assert client.post("/auth/register", json=payload).status_code == 201
    assert client.post("/auth/register", json=payload).status_code == 409


def test_login_wrong_password(client):
    register_and_login(client)
    response = client.post(
        "/auth/login",
        json={"email": "akshit@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_register_short_password_rejected(client):
    response = client.post(
        "/auth/register",
        json={"name": "A", "email": "a@example.com", "password": "short"},
    )
    assert response.status_code == 422


def test_me_requires_token(client):
    assert client.get("/auth/me").status_code in (401, 403)


def test_me_returns_current_user(client, auth_headers):
    response = client.get("/auth/me", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "akshit@example.com"
