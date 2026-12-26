from uuid import uuid4

from fastapi.testclient import TestClient

from app.auth import SUPERADMIN_PASSWORD, SUPERADMIN_USERNAME
from app.main import app


def test_signed_in_user_can_change_password():
    guest = TestClient(app)
    denied = guest.post(
        "/api/change-password",
        json={
            "current_password": SUPERADMIN_PASSWORD,
            "new_password": "Changed-2026",
            "confirm_password": "Changed-2026",
        },
    )
    assert denied.status_code == 401

    suffix = uuid4().hex[:8]
    owner = TestClient(app)
    signed = owner.post("/api/login", json={"username": SUPERADMIN_USERNAME, "password": SUPERADMIN_PASSWORD})
    assert signed.status_code == 200, signed.text

    created = owner.post(
        "/api/clients",
        json={
            "name": f"Plant {suffix}",
            "admin_name": "Plant Admin",
            "admin_username": f"admin{suffix}",
            "admin_password": "Plant-2026",
        },
    )
    assert created.status_code == 200, created.text

    user = TestClient(app)
    login = user.post("/api/login", json={"username": f"admin{suffix}", "password": "Plant-2026"})
    assert login.status_code == 200, login.text
    assert login.json()["must_change_password"] is True

    mismatch = user.post(
        "/api/change-password",
        json={
            "current_password": "Plant-2026",
            "new_password": "Plant-New-2026",
            "confirm_password": "Plant-Other",
        },
    )
    assert mismatch.status_code == 400

    short = user.post(
        "/api/change-password",
        json={
            "current_password": "Plant-2026",
            "new_password": "short",
            "confirm_password": "short",
        },
    )
    assert short.status_code == 400

    wrong = user.post(
        "/api/change-password",
        json={
            "current_password": "wrong-password",
            "new_password": "Plant-New-2026",
            "confirm_password": "Plant-New-2026",
        },
    )
    assert wrong.status_code == 400

    changed = user.post(
        "/api/change-password",
        json={
            "current_password": "Plant-2026",
            "new_password": "Plant-New-2026",
            "confirm_password": "Plant-New-2026",
        },
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["must_change_password"] is False

    old = TestClient(app)
    assert old.post("/api/login", json={"username": f"admin{suffix}", "password": "Plant-2026"}).status_code == 401

    again = TestClient(app)
    fresh = again.post("/api/login", json={"username": f"admin{suffix}", "password": "Plant-New-2026"})
    assert fresh.status_code == 200, fresh.text
    assert fresh.json()["must_change_password"] is False
    me = again.get("/api/me")
    assert me.status_code == 200
    assert me.json()["must_change_password"] is False
