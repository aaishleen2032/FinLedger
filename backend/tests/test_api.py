from datetime import date
from decimal import Decimal
from uuid import uuid4

from database import SessionLocal
from seed import seed
from services.ledger import shift

today = date.today()
day = today.isoformat()


def register(c):
    data = {"email": f"{uuid4()}@example.org", "name": "Test", "password": uuid4().hex}
    r = c.post("/auth/signup", json=data)
    assert r.status_code == 201 and "hashed_password" not in r.text
    return data, c.get("/accounts").json()[0]["id"]


def test_auth(client):
    c = client
    assert c.get("/accounts").status_code == 401
    assert (
        c.post("/auth/login", headers={"Origin": "https://other.invalid"}).status_code
        == 403
    )
    assert c.post("/auth/login", headers={"X-FinLedger": ""}).status_code == 403
    data, _ = register(c)
    assert (
        c.post(
            "/auth/signup", json={**data, "email": data["email"].upper()}
        ).status_code
        == 409
    )
    old = c.cookies.get("refresh")
    assert c.post("/auth/refresh").status_code == 200
    assert (
        c.post("/auth/refresh", headers={"Cookie": f"refresh={old}"}).status_code == 401
    )
    assert c.put("/auth/me", json={"name": "Edited"}).json()["name"] == "Edited"
    password = uuid4().hex
    before = c.cookies.get("access")
    assert (
        c.put(
            "/auth/password", json={"current": data["password"], "password": password}
        ).status_code
        == 200
    )
    assert c.get("/auth/me", headers={"Cookie": f"access={before}"}).status_code == 401
    assert c.post("/auth/logout").status_code == 204
    assert c.get("/auth/me").status_code == 401
    data.pop("name")
    assert c.post("/auth/login", json=data).status_code == 401
    assert c.post("/auth/login", json={**data, "password": password}).status_code == 200
    r = c.post("/auth/signup", json={**data, "password": "秘密" * 30, "name": "test"})
    assert r.status_code == 422 and "秘密" not in r.text


def test_isolation_and_validation(client):
    c = client
    _, a = register(c)
    body = {
        "amount": 1000,
        "date": day,
        "category": "Housing",
        "account_id": a,
        "description": "=cmd()",
    }
    row = c.post("/transactions/expense", json=body).json()
    assert "'=cmd()" in c.get("/export.csv").text
    assert (
        c.post("/transactions/expense", json={**body, "amount": "1.001"}).status_code
        == 422
    )
    assert (
        c.post("/transactions/expense", json={**body, "user_id": 2}).status_code == 422
    )
    assert not c.get("/transactions", params={"q": "' OR 1=1 --"}).json()["items"]
    _, b = register(c)
    assert c.delete(f"/accounts/{a}").status_code == 404
    path = f"/transactions/expense/{row['id']}"
    assert c.delete(path).status_code == 404
    assert c.put(path, json=body).status_code == 404
    assert c.post("/transactions/expense", json=body).status_code == 404
    assert (
        c.post(
            "/transfers",
            json={"account_id": b, "destination_id": a, "amount": 1, "date": day},
        ).status_code
        == 404
    )
    assert not c.get("/transactions").json()["total"]
    assert "Housing" not in c.get("/export.csv").text


def test_atomic_csv(client):
    c = client
    _, a = register(c)
    content = f"posted,kind,category,amount\n{day},expense,Rent,25.20\n"
    body = {"account_id": a, "content": content, "mapping": {"date": "posted"}}
    assert c.post("/statements/preview", json=body).json()["count"] == 1
    bad = c.post(
        "/statements/import",
        json={**body, "content": content + "bad,expense,Milk,20\n"},
    ).json()
    assert bad["errors"][0]["row"] == 3 and not bad["committed"]
    assert c.get("/transactions").json()["total"] == 0
    assert c.post("/statements/import", json=body).json()["committed"]
    assert (
        c.post("/statements/import", json=body)
        .json()["errors"][0]["reason"]
        .startswith("Duplicate")
    )
    assert c.get("/transactions").json()["total"] == 1


def test_ledger(client):
    c = client
    _, a = register(c)
    b = c.post("/accounts", json={"name": "Cash", "kind": "Cash", "opening": 0}).json()[
        "id"
    ]

    def post(path, **values):
        r = c.post("/" + path, json=values)
        assert r.status_code == 201, r.text
        return r.json()

    post("transactions/income", date=day, category="Pay", account_id=a, amount=1000)
    post("transactions/expense", date=day, category="Food", account_id=a, amount=120)
    post("transfers", account_id=a, destination_id=b, amount=300, date=day)
    post(
        "investments",
        account_id=a,
        name="Fund",
        investment_type="Equity",
        investment_date=day,
        amount=100,
        valuation=130,
    )
    budget = post("budgets", amount=200, month=day, category="food", warning=60)
    assert Decimal(budget["remaining"]) == 80
    loan = post(
        "loans",
        name="Debt",
        loan_type="Other",
        principal_amount=500,
        outstanding_amount=250,
        start_date=shift(today, -12).isoformat(),
        end_date=shift(today, 12).isoformat(),
        interest_rate=5,
    )
    post(
        "payments",
        account_id=a,
        loan_id=loan["id"],
        date=day,
        principal=50,
        interest=10,
    )
    assert c.delete(f"/accounts/{a}").status_code == 409
    assert c.get("/accounts").status_code == 200
    r = c.get("/dashboard", params={"start": day, "end": day}).json()
    assert [
        Decimal(r[x])
        for x in ("income", "expense", "savings", "assets", "liabilities", "net")
    ] == [1000, 130, 870, 850, 200, 650]
    post(
        "rules",
        kind="expense",
        next_due=day,
        account_id=a,
        category="Bills",
        amount=50,
        frequency="Monthly",
    )
    assert c.post("/rules/run").json() == {"posted": 1}
    assert c.post("/rules/run").json() == {"posted": 0}
    assert shift(date(2024, 2, 29), 1, 31) == date(2024, 3, 31)


def test_demo(client):
    with SessionLocal() as db:
        seed(db, today)
    preview = client.get("/demo/preview").json()
    assert len(preview) == 6
    assert all(set(row) == {"month", "income", "expense"} for row in preview)
    assert client.get("/auth/session").json() is None
    demo = client.post("/auth/demo").json()
    assert demo["demo"]
    last_month = max(row["month"] for row in client.get("/budgets").json())
    assert demo["demo_month"] == last_month
    assert preview[-1]["month"] == last_month
    assert client.get("/auth/session").json()["demo_month"] == last_month
    assert client.post("/auth/refresh").json()["demo_month"] == last_month
    assert client.get("/transactions").json()["total"] >= 180
    assert client.post("/rules/run").status_code == 403


def test_disabled_preview(client, monkeypatch):
    monkeypatch.setattr("routers.dashboard.DEMO", False)
    assert client.get("/demo/preview").json() == []
