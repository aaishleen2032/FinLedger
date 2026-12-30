from io import BytesIO
from uuid import uuid4

from PIL import Image
from sqlalchemy import select

from database import SessionLocal
from models import Account, Income, SessionToken, User
from tests.test_api import register


def test_identity_and_preferences(client):
    data, _ = register(client)
    handle = "tester_" + uuid4().hex[:10]
    profile = {
        "first_name": "Test",
        "last_name": "User",
        "username": handle,
        "bio": "Learning about budgets",
    }
    assert client.put("/auth/me", json=profile).status_code == 400
    r = client.put("/auth/me", json={**profile, "current": data["password"]})
    assert r.json()["name"] == "Test User"
    assert "current" not in r.json()
    assert (
        client.put(
            "/auth/me", json={**profile, "email": "unsafe@example.org"}
        ).status_code
        == 422
    )
    prefs = {
        "appearance": "dark",
        "currency": "USD",
        "inr_per_unit": "80",
        "notifications": False,
        "budget_warnings": False,
        "dashboard_range": "Year",
    }
    assert client.put("/auth/preferences", json=prefs).status_code == 200
    assert (
        client.put("/auth/preferences", json={**prefs, "inr_per_unit": 0}).status_code
        == 422
    )
    client.post("/auth/logout")
    data.pop("name")
    saved = client.post("/auth/login", json=data).json()
    assert (
        saved["username"] == handle
        and saved["appearance"] == "dark"
        and not saved["notifications"]
    )
    second, _ = register(client)
    assert (
        client.put(
            "/auth/me",
            json={**profile, "username": handle.upper(), "current": second["password"]},
        ).status_code
        == 409
    )


def test_avatar_validation_and_ownership(client):
    data, _ = register(client)

    def upload(content, media="image/png"):
        return client.put(
            "/auth/avatar", content=content, headers={"content-type": media}
        )

    buf = BytesIO()
    Image.new("RGB", (40, 30), "green").save(buf, "PNG")
    assert upload(b"fake").status_code == 422
    assert upload(buf.getvalue(), "image/jpeg").status_code == 422
    assert upload(b"<svg/>", "image/svg+xml").status_code == 415
    assert upload(b"x" * 2097153).status_code == 413
    version = upload(buf.getvalue()).json()["avatar_version"]
    assert upload(buf.getvalue()).json()["avatar_version"] != version
    r = client.get("/auth/avatar")
    assert r.headers["content-type"] == "image/jpeg"
    assert Image.open(BytesIO(r.content)).size == (256, 256)
    register(client)
    assert client.get("/auth/avatar").status_code == 404
    data.pop("name")
    client.post("/auth/login", json=data)
    assert client.delete("/auth/avatar").json()["avatar_version"] is None
    assert client.get("/auth/avatar").status_code == 404


def test_delete_is_authenticated_and_scoped(client):
    _, other = register(client)
    data, a = register(client)
    uid = client.get("/auth/me").json()["id"]
    client.post(
        "/transactions/income",
        json={"amount": 5, "account_id": a, "date": "2025-12-01", "category": "Demo"},
    )
    body = {"current": data["password"], "confirmation": "DELETE"}
    assert (
        client.request(
            "DELETE", "/auth/me", json={**body, "confirmation": "no"}
        ).status_code
        == 422
    )
    assert (
        client.request(
            "DELETE", "/auth/me", json={**body, "current": "wrong"}
        ).status_code
        == 400
    )
    assert client.request("DELETE", "/auth/me", json=body).status_code == 204
    assert client.get("/auth/me").status_code == 401
    with SessionLocal() as db:
        assert db.get(User, uid) is None and db.get(Account, other)
        for model in (SessionToken, Account, Income):
            assert not db.scalar(select(model.id).where(model.user_id == uid))
