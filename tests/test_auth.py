"""Registration, login, reset, and who may call the admin check."""

from tests.conftest import auth_header, error_text
from tests.support import capture_mail, mail_token, register

def test_register_rejects_mismatched_passwords(client):
    res = register(client, password_confirm="secret13")
    assert res.status_code == 422
    assert error_text(res) == "Value error, passwords do not match"

def test_register_rejects_a_username_with_digits(client):
    res = register(client, username="player1")
    assert res.status_code == 422
    assert "username must contain letters only" in error_text(res)

def test_register_requires_privacy_consent(client):
    res = register(client, privacy_consent=False)
    assert res.status_code == 422
    assert "privacy consent is required" in error_text(res)

def test_register_and_login(client, monkeypatch):
    mail = capture_mail(monkeypatch)
    payload = {
        "email": "newuser@example.com",
        "username": "NewUser",
        "password": "secret12",
        "password_confirm": "secret12",
        "privacy_consent": True,
    }
    reg = client.post("/api/auth/register", json=payload)
    assert reg.status_code == 201
    assert "access_token" not in reg.json()
    token = mail_token(mail[-1])
    confirmed = client.post("/api/auth/verify-email", json={"token": token})
    assert confirmed.status_code == 200

    blocked = client.post(
        "/api/auth/login",
        json={"email": "newuser@example.com", "password": "secret12"},
    )
    # The account is confirmed above, so this login must succeed.
    assert blocked.status_code == 200
    assert "access_token" in blocked.json()

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {blocked.json()['access_token']}"})
    assert me.status_code == 200
    data = me.json()
    assert data["email"] == "newuser@example.com"
    assert data["username"] == "NewUser"
    assert data["role"] == "user"

def test_register_stores_email_in_lowercase(client, monkeypatch):
    mail = capture_mail(monkeypatch)
    res = register(client, email="Edge.User@Example.com")
    assert res.status_code == 201, res.text
    token = mail_token(mail[-1])
    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 200
    login = client.post(
        "/api/auth/login",
        json={"email": "edge.user@example.com", "password": "secret12"},
    )
    assert login.status_code == 200, login.text
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
    assert me.json()["email"] == "edge.user@example.com"

def test_register_accepts_password_past_20(client, monkeypatch):
    mail = capture_mail(monkeypatch)
    password = "s" * 40
    res = client.post(
        "/api/auth/register",
        json={
            "email": "longpass@example.com",
            "username": "LongPass",
            "password": password,
            "password_confirm": password,
            "privacy_consent": True,
        },
    )
    assert res.status_code == 201, res.text
    token = mail_token(mail[-1])
    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 200
    login = client.post(
        "/api/auth/login",
        json={"email": "longpass@example.com", "password": password},
    )
    assert login.status_code == 200

def test_register_one_account_per_ip_per_day(client):
    first = {
        "email": "dayone@example.com",
        "username": "DayOne",
        "password": "secret12",
        "password_confirm": "secret12",
        "privacy_consent": True,
    }
    assert client.post("/api/auth/register", json=first).status_code == 201

    second = {
        "email": "daytwo@example.com",
        "username": "DayTwo",
        "password": "secret12",
        "password_confirm": "secret12",
        "privacy_consent": True,
    }
    again = client.post("/api/auth/register", json=second)
    assert again.status_code == 429
    assert again.json()["detail"] == "Only one account per day from this IP"

    from fastapi.testclient import TestClient

    from main import app

    other_ip = {
        "email": "otherip@example.com",
        "username": "OtherIp",
        "password": "secret12",
        "password_confirm": "secret12",
        "privacy_consent": True,
    }
    with TestClient(app, client=("203.0.113.9", 1234)) as other:
        created = other.post("/api/auth/register", json=other_ip)
    assert created.status_code == 201, created.text

def test_unconfirmed_email_can_resend_but_not_change_password(client, monkeypatch):
    mail = capture_mail(monkeypatch)
    payload = {
        "email": "twice@example.com",
        "username": "TwiceUser",
        "password": "secret12",
        "password_confirm": "secret12",
        "privacy_consent": True,
    }
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert len(mail) == 1

    resent = client.post("/api/auth/register", json={**payload, "username": "TwiceOther"})
    assert resent.status_code == 201, resent.text
    assert len(mail) == 2
    assert "verify-email" in mail[-1]["text"]

    changed = client.post(
        "/api/auth/register",
        json={**payload, "password": "otherpass", "password_confirm": "otherpass"},
    )
    assert changed.status_code == 400
    assert changed.json()["detail"] == "Email already registered"

    taken = client.post(
        "/api/auth/register",
        json={
            "email": "othername@example.com",
            "username": "TwiceUser",
            "password": "secret12",
            "password_confirm": "secret12",
            "privacy_consent": True,
        },
    )
    assert taken.status_code == 400
    assert taken.json()["detail"] == "Username already taken"

def test_unverified_email_cannot_login(client, db_session, regular_user):
    regular_user.email_verified = False
    db_session.commit()

    res = client.post(
        "/api/auth/login",
        json={"email": regular_user.email, "password": "player1"},
    )
    assert res.status_code == 403
    assert res.json()["detail"] == "Email is not confirmed"

def test_unconfirmed_forgot_password_sends_a_verify_link(client, monkeypatch):
    mail = capture_mail(monkeypatch)
    assert register(client).status_code == 201
    mail.clear()
    forgot = client.post("/api/auth/forgot-password", json={"email": "edge@example.com"})
    assert forgot.status_code == 200, forgot.text
    assert len(mail) == 1
    assert "verify-email?token=" in mail[-1]["text"]
    assert "reset-password?token=" not in mail[-1]["text"]

def test_login_invalid_password(client, regular_user):
    res = client.post(
        "/api/auth/login",
        json={"email": regular_user.email, "password": "wrongpass"},
    )
    assert res.status_code == 401

def test_login_locks_after_repeated_failures(client, regular_user):
    from app.rate_limit import LOGIN_MAX_PER_EMAIL

    for _ in range(LOGIN_MAX_PER_EMAIL):
        res = client.post(
            "/api/auth/login",
            json={"email": regular_user.email, "password": "wrongpass"},
        )
        assert res.status_code == 401

    locked = client.post(
        "/api/auth/login",
        json={"email": regular_user.email, "password": "player1"},
    )
    assert locked.status_code == 429
    assert locked.json()["detail"] == "Too many login attempts"

def test_password_reset_replaces_password_and_old_sessions(client, regular_user, monkeypatch):
    mail = capture_mail(monkeypatch)
    headers = auth_header(client, regular_user.email, "player1")
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    unknown = client.post("/api/auth/forgot-password", json={"email": "missing@example.com"})
    assert unknown.status_code == 200
    assert mail == []

    forgot = client.post("/api/auth/forgot-password", json={"email": regular_user.email})
    assert forgot.status_code == 200, forgot.text
    assert len(mail) == 1
    token = mail_token(mail[-1])

    mismatch = client.post(
        "/api/auth/reset-password",
        json={"token": token, "password": "newpass1", "password_confirm": "newpass2"},
    )
    assert mismatch.status_code == 422

    reset = client.post(
        "/api/auth/reset-password",
        json={"token": token, "password": "newpass1", "password_confirm": "newpass1"},
    )
    assert reset.status_code == 200, reset.text

    old = client.post(
        "/api/auth/login",
        json={"email": regular_user.email, "password": "player1"},
    )
    assert old.status_code == 401
    assert client.get("/api/auth/me", headers=headers).status_code == 401

    fresh = client.post(
        "/api/auth/login",
        json={"email": regular_user.email, "password": "newpass1"},
    )
    assert fresh.status_code == 200

    reused = client.post(
        "/api/auth/reset-password",
        json={"token": token, "password": "another1", "password_confirm": "another1"},
    )
    assert reused.status_code == 400

def test_refresh_accepts_only_a_refresh_token(client, regular_user):
    login = client.post(
        "/api/auth/login",
        json={"email": regular_user.email, "password": "player1"},
    )
    assert login.status_code == 200
    access = login.json()["access_token"]
    refresh = login.json()["refresh_token"]

    denied = client.post("/api/auth/refresh", json={"refresh_token": access})
    assert denied.status_code == 401

    renewed = client.post("/api/auth/refresh", json={"refresh_token": refresh})
    assert renewed.status_code == 200, renewed.text
    me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {renewed.json()['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == regular_user.email

def test_logout_revokes_tokens(client, regular_user):
    login = client.post(
        "/api/auth/login",
        json={"email": regular_user.email, "password": "player1"},
    )
    assert login.status_code == 200
    access = login.json()["access_token"]
    refresh = login.json()["refresh_token"]
    headers = {"Authorization": f"Bearer {access}"}

    out = client.post("/api/auth/logout", headers=headers)
    assert out.status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    again = client.post("/api/auth/refresh", json={"refresh_token": refresh})
    assert again.status_code == 401

def test_admin_check_is_admin_only(client, admin_user, regular_user):
    player = auth_header(client, regular_user.email, "player1")
    admin = auth_header(client, admin_user.email, "adminpass")
    assert client.get("/api/auth/admin-check", headers=player).status_code == 403
    assert client.get("/api/auth/admin-check", headers=admin).status_code == 200
    assert client.get("/api/auth/admin-check").status_code == 401
