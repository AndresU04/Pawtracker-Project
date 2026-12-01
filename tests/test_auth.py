from app.extensions import db
from app.models import User

from .conftest import PASSWORD


def test_register_success_and_password_is_hashed(client, app):
    resp = client.post("/api/v1/auth/register",
                       json={"email": "New@Test.io", "password": "supersecret1", "full_name": "New User"})
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["email"] == "new@test.io" and body["role"] == "adopter"
    assert "password" not in body and "password_hash" not in body
    stored = db.session.query(User).filter_by(email="new@test.io").one()
    assert stored.password_hash != "supersecret1"
    assert stored.password_hash.startswith(("scrypt:", "pbkdf2:"))


def test_register_ignores_role_escalation(client):
    resp = client.post("/api/v1/auth/register",
                       json={"email": "x@test.io", "password": "supersecret1",
                             "full_name": "X", "role": "admin"})
    assert resp.status_code == 201
    assert resp.get_json()["role"] == "adopter"


def test_register_duplicate_email_409(client, world):
    resp = client.post("/api/v1/auth/register",
                       json={"email": world.admin, "password": "supersecret1", "full_name": "Dup"})
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "email_taken"


def test_register_validation_errors_422(client):
    resp = client.post("/api/v1/auth/register",
                       json={"email": "not-an-email", "password": "short"})
    assert resp.status_code == 422
    details = resp.get_json()["error"]["details"]
    assert {"email", "password", "full_name"} <= set(details)


def test_register_bad_json_400(client):
    resp = client.post("/api/v1/auth/register", data="nope", content_type="application/json")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "invalid_json"


def test_login_success(client, world):
    resp = client.post("/api/v1/auth/login", json={"email": world.adopter1, "password": PASSWORD})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["token_type"] == "Bearer" and body["access_token"]


def test_login_wrong_password_and_unknown_user_same_401(client, world):
    bad_pw = client.post("/api/v1/auth/login", json={"email": world.adopter1, "password": "wrong-password"})
    unknown = client.post("/api/v1/auth/login", json={"email": "ghost@test.io", "password": "whatever123"})
    assert bad_pw.status_code == unknown.status_code == 401
    assert bad_pw.get_json() == unknown.get_json()


def test_me_requires_token(client):
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_rejects_garbage_token(client):
    resp = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert resp.status_code == 401
    assert resp.get_json()["error"]["code"] == "invalid_token"


def test_me_with_valid_token(client, world, auth):
    resp = client.get("/api/v1/auth/me", headers=auth(world.staff_a))
    assert resp.status_code == 200
    assert resp.get_json()["role"] == "staff"


def test_expired_token_401(client, world, app):
    import jwt
    from datetime import datetime, timedelta, timezone
    token = jwt.encode({"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                       app.config["SECRET_KEY"], algorithm="HS256")
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401
    assert resp.get_json()["error"]["code"] == "token_expired"


def test_unknown_route_returns_json_404(client):
    resp = client.get("/api/v1/nope")
    assert resp.status_code == 404
    assert "error" in resp.get_json()
