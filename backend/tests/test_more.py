from datetime import date
from decimal import Decimal
from uuid import uuid4

from services.ledger import shift
from tests.test_api import register
from utils.throttle import buckets


def test_refresh_and_guest(client):
    assert client.get("/auth/session").json() is None
    data, _ = register(client)
    client.cookies.delete("access")
    assert client.get("/dashboard").status_code == 401
    r = client.post("/auth/refresh")
    assert r.json()["email"] == data["email"]
    headers = r.headers.get_list("set-cookie")
    assert len(headers) == 2 and all(
        "HttpOnly" in h and "samesite=strict" in h.lower() for h in headers
    )
    client.cookies.set("access", "malformed")
    assert (
        client.get("/auth/me", headers={"cookie": "access=malformed"}).status_code
        == 401
    )


def test_rate_limit(client):
    buckets.cache_clear()
    try:
        for _ in range(30):
            assert client.post("/auth/login", json={}).status_code == 422
        assert client.post("/auth/login", json={}).status_code == 429
    finally:
        buckets.cache_clear()


def test_scenarios_and_foreign_keys(client):
    _, a = register(client)
    data = {"kind": "ctc", "name": "Scenario", "inputs": {"ctc": 1200000}}
    r = client.post("/scenarios", json=data)
    key = r.json()["id"]
    bad = {**data, "inputs": {"ctc": 20, "injected": True}}
    assert client.post("/scenarios", json=bad).status_code == 422
    loan = client.post(
        "/loans",
        json={
            "name": "Bike",
            "loan_type": "Vehicle",
            "principal_amount": 500,
            "outstanding_amount": 250,
            "start_date": "2023-01-01",
            "end_date": "2028-01-01",
            "interest_rate": 1,
        },
    ).json()
    _, b = register(client)
    assert client.get("/scenarios").json() == []
    assert client.put(f"/scenarios/{key}", json=data).status_code == 404
    assert client.delete(f"/scenarios/{key}").status_code == 404
    for acct in (a, b):
        r = client.post(
            "/payments",
            json={
                "loan_id": loan["id"],
                "account_id": acct,
                "date": date.today().isoformat(),
                "principal": 50,
                "interest": 0,
            },
        )
        assert r.status_code == 404


def test_history_and_search(client):
    _, account = register(client)
    first = date(2025, 1, 1)
    for i, amount in enumerate(["10.03", "35.44", "14.00"]):
        r = client.post(
            "/transactions/expense",
            json={
                "date": shift(first, i).isoformat(),
                "category": "Rent",
                "amount": amount,
                "account_id": account,
            },
        )
        assert r.status_code == 201
    response = client.get(
        "/transactions",
        params={
            "start": "2025-02-01",
            "sort": "highest",
            "category": "rent",
            "size": 1,
            "page": 2,
        },
    ).json()
    assert response["total"] == 2 and Decimal(response["items"][0]["amount"]) == 14
    r = client.get("/dashboard?start=2025-02-01&end=2025-02-28").json()
    assert r["rate"] is None and Decimal(r["savings"]) == Decimal("-35.44")
    assert Decimal(r["history"][-2]["expense"]) == Decimal("10.03")
    assert client.get("/dashboard?start=2025-02-28&end=2025-02-01").status_code == 422


def test_invalid_input_never_echoes_password(client):
    password = uuid4().hex
    response = client.post(
        "/auth/signup",
        json={"email": "wrong", "password": password, "name": "<script>"},
    )
    assert response.status_code == 422 and password not in response.text
    for path, body in [
        ("calculate-ctc", {"ctc": -10}),
        ("calculate-emi", {"principal": 1, "months": 0, "annualRate": 0}),
        ("calculate-tax", {"salary": "Infinity"}),
        ("compare-offers", {"offers": []}),
    ]:
        assert client.post("/" + path, json=body).status_code == 422
    growth = client.post(
        "/calculate-growth", json={"initial": 500, "monthly": 20, "rate": 0, "years": 2}
    )
    assert Decimal(growth.json()["value"]) == 980


def test_production_requires_https_and_secure_cookies():
    import pytest

    from config import validate_origins

    validate_origins(["https://finance.example.org"], True, True)
    for origin, secure in [
        ("http://finance.example.org", True),
        ("https://finance.example.org", False),
        ("https://*.example.org", True),
        ("https://finance.example.org/path", True),
        ("https://", True),
    ]:
        with pytest.raises(RuntimeError):
            validate_origins([origin], secure, True)
