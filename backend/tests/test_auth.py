from flask_jwt_extended import create_access_token

from app.auth import admin_required
from app.extensions import db
from app.models import ROLE_ADMIN, User

EMAIL = "ana@example.com"
PASSWORD = "parola-sigura"
NAME = "Ana Popescu"


def register(client, email=EMAIL, password=PASSWORD, name=NAME):
    return client.post(
        "/api/auth/register", json={"name": name, "email": email, "password": password}
    )


def login(client, email=EMAIL, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_login_me(client):
    res = register(client, email="  Ana@Example.com ", name=f"  {NAME} ")
    assert res.status_code == 201
    user = res.get_json()["user"]
    assert user["name"] == NAME
    assert user["email"] == EMAIL
    assert user["role"] == "CETATEAN"
    assert len(user["id"]) == 36
    assert "password_hash" not in user

    res = login(client, email="ANA@example.com")
    assert res.status_code == 200
    token = res.get_json()["access_token"]

    res = client.get("/api/auth/me", headers=bearer(token))
    assert res.status_code == 200
    assert res.get_json()["user"] == user


def test_register_duplicate_email(client):
    register(client)
    res = register(client, email=EMAIL.upper())
    assert res.status_code == 409
    assert "error" in res.get_json()


def test_register_validation(client):
    assert register(client, email="nu-e-email").status_code == 400
    assert register(client, password="scurta").status_code == 400
    assert register(client, password=12345678).status_code == 400
    assert register(client, name="   ").status_code == 400
    assert register(client, name="a" * 101).status_code == 400
    assert register(client, name=None).status_code == 400
    assert register(client, name="Ana\x00").status_code == 400
    assert register(client, email="ana\x00@example.com").status_code == 400
    assert login(client, email="ana\x00@example.com").status_code == 400
    assert client.post("/api/auth/register", data="x").status_code == 400
    assert client.post("/api/auth/register", json=[1]).status_code == 400


def test_login_same_error_for_unknown_email_and_wrong_password(client):
    register(client)
    wrong_password = login(client, password="alta-parola")
    unknown_email = login(client, email="nimeni@example.com")
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.get_json() == unknown_email.get_json()


def test_me_requires_valid_token(client):
    assert client.get("/api/auth/me").status_code == 401
    res = client.get("/api/auth/me", headers=bearer("nu.e.token"))
    assert res.status_code == 401
    assert "error" in res.get_json()


def test_admin_required(app, client):
    @app.get("/test-admin")
    @admin_required
    def only_admin():
        return {"ok": True}

    register(client)
    citizen_token = login(client).get_json()["access_token"]
    assert client.get("/test-admin", headers=bearer(citizen_token)).status_code == 403

    admin_token = create_access_token(identity="x", additional_claims={"role": ROLE_ADMIN})
    assert client.get("/test-admin", headers=bearer(admin_token)).status_code == 200


def test_create_admin_command(app):
    runner = app.test_cli_runner()
    answers = f"{NAME}\n{PASSWORD}\n{PASSWORD}\n"
    res = runner.invoke(args=["create-admin", "Admin@Example.com"], input=answers)
    assert res.exit_code == 0, res.output
    admin = db.session.scalar(db.select(User).filter_by(email="admin@example.com"))
    assert admin.role == ROLE_ADMIN and admin.name == NAME and admin.check_password(PASSWORD)

    res = runner.invoke(args=["create-admin", "admin@example.com"], input=answers)
    assert res.exit_code != 0
    assert "Există deja" in res.output


def test_login_checks_a_hash_even_for_unknown_email(client, monkeypatch):
    import app.auth

    checked = []
    real_check = app.auth.check_password_hash

    def spy(pwhash, password):
        checked.append(pwhash)
        return real_check(pwhash, password)

    monkeypatch.setattr(app.auth, "check_password_hash", spy)
    register(client)

    assert login(client, email="nimeni@example.com").status_code == 401
    assert login(client, email=None).status_code == 401
    assert checked == [app.auth.DUMMY_HASH, app.auth.DUMMY_HASH]

    assert login(client, password="alta-parola").status_code == 401
    assert login(client, password=None).status_code == 401
    assert login(client).status_code == 200
    assert len(checked) == 5 and app.auth.DUMMY_HASH not in checked[2:]
