from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import ConfigDict, create_model
from sqlalchemy import func, select

from models import (
    Account,
    Budget,
    Goal,
    Investment,
    Loan,
    Payment,
    Rule,
    Scenario,
    Transfer,
)
from schemas import ledger as schema
from schemas.common import Id
from services.ledger import (
    accounts,
    goal_progress,
    months,
    paid,
    prepare,
    progress,
    run_rules,
)
from services.queries import POSTINGS, find, owned, postings, search
from services.statements import export, process
from utils.security import DB, Viewer, Writer

router = APIRouter(tags=["Ledger"])


@router.get("/transactions", response_model=schema.Page)
def transactions(
    db: DB,
    user: Viewer,
    start: date | None = None,
    end: date | None = None,
    q: str = Query("", max_length=100),
    category: str = Query("", max_length=80),
    sort: Literal["newest", "oldest", "highest", "lowest"] = "newest",
    kind: schema.Kind | None = None,
    page: int = Query(1, ge=1, le=1000000),
    size: int = Query(20, ge=1, le=100),
):
    if start and end and start > end:
        raise HTTPException(422, "Start must precede end")
    query = search(user.id, start, end, q, category, sort, kind)
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    categories = db.scalars(
        select(postings(user.id).c.category).distinct().order_by("category")
    ).all()
    return {
        "items": db.execute(query.offset((page - 1) * size).limit(size))
        .mappings()
        .all(),
        "total": total,
        "categories": categories,
    }


def save_transaction(db, user, kind, data, key=None):
    model = POSTINGS[kind]
    row = find(db, model, user.id, key, True) if key else model(user_id=user.id)
    for field, value in prepare(db, user.id, model, data).items():
        setattr(row, field, value)
    db.add(row)
    db.commit()
    return {"id": row.id, "kind": kind, **data.model_dump()}


@router.post(
    "/transactions/{kind}", status_code=201, response_model=schema.TransactionRow
)
def create_transaction(
    kind: schema.Kind, data: schema.Transaction, db: DB, user: Writer
):
    return save_transaction(db, user, kind, data)


@router.put("/transactions/{kind}/{key}", response_model=schema.TransactionRow)
def edit_transaction(
    kind: schema.Kind, key: Id, data: schema.Transaction, db: DB, user: Writer
):
    return save_transaction(db, user, kind, data, key)


@router.delete("/transactions/{kind}/{key}", status_code=204)
def delete_transaction(kind: schema.Kind, key: Id, db: DB, user: Writer):
    db.delete(find(db, POSTINGS[kind], user.id, key))
    db.commit()


@router.post("/statements/{action}", response_model=schema.ImportResult)
def statement(
    action: Literal["preview", "import"], data: schema.ImportInput, db: DB, user: Writer
):
    return process(db, user, data, action == "import")


@router.get("/export.csv", response_class=Response)
def download(db: DB, user: Viewer):
    return Response(
        export(db, user.id),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=finledger.csv"},
    )


@router.post("/rules/run")
def post_due(db: DB, user: Writer):
    count = run_rules(db, user.id, date.today())
    db.commit()
    return {"posted": count}


def resource(path, model, request, **computed):
    fields = {k: (f.annotation, ...) for k, f in request.model_fields.items()}
    fields.update({k: (v, ...) for k, v in computed.items()})
    response = create_model(
        model.__name__ + "View",
        id=(int, ...),
        **fields,
        __config__=ConfigDict(from_attributes=True),
    )

    def view(row, db, uid, balances=None):
        values = {k: getattr(row, k) for k in request.model_fields}
        if model is Account:
            values["balance"] = (
                balances[row.id]
                if balances is not None
                else {a.id: v for a, v in accounts(db, uid, date.today())}[row.id]
            )
        elif model is Loan:
            values.update(
                emi=row.emi,
                months=months(row.start_date, row.end_date),
                remaining=row.outstanding_amount - paid(db, uid, row.id),
            )
        elif model is Goal:
            values.update(goal_progress(row, date.today()))
        elif model is Budget:
            values.update(progress(db, uid, row))
        return response(id=row.id, **values)

    @router.get(path, response_model=list[response], name="List " + path[1:])
    def listing(db: DB, user: Viewer):
        balances = (
            {a.id: v for a, v in accounts(db, user.id, date.today())}
            if model is Account
            else None
        )
        return [
            view(row, db, user.id, balances)
            for row in db.scalars(owned(model, user.id).order_by(model.id.desc()))
        ]

    @router.post(
        path, response_model=response, name="Create " + model.__name__, status_code=201
    )
    def create(data: request, db: DB, user: Writer):
        row = model(user_id=user.id, **prepare(db, user.id, model, data))
        db.add(row)
        db.commit()
        return view(row, db, user.id)

    @router.put(
        path + "/{key}", response_model=response, name="Update " + model.__name__
    )
    def update(key: Id, data: request, db: DB, user: Writer):
        row = find(db, model, user.id, key, True)
        for k, v in prepare(db, user.id, model, data, row).items():
            setattr(row, k, v)
        db.commit()
        return view(row, db, user.id)

    @router.delete(path + "/{key}", status_code=204, name="Delete " + model.__name__)
    def remove(key: Id, db: DB, user: Writer):
        db.delete(find(db, model, user.id, key))
        db.commit()


resource("/accounts", Account, schema.AccountInput, balance=Decimal)
resource("/transfers", Transfer, schema.TransferInput)
resource(
    "/budgets",
    Budget,
    schema.BudgetInput,
    spent=Decimal,
    remaining=Decimal,
    utilization=Decimal,
)
resource("/rules", Rule, schema.RuleInput)
resource("/investments", Investment, schema.InvestmentInput)
resource("/goals", Goal, schema.GoalInput, progress=Decimal, monthly=Decimal)
resource("/loans", Loan, schema.LoanInput, emi=Decimal, months=int, remaining=Decimal)
resource("/payments", Payment, schema.PaymentInput)
resource("/scenarios", Scenario, schema.ScenarioInput)
