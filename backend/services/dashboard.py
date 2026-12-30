from collections import defaultdict
from datetime import date
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select

from models import Budget, Goal, Investment, Loan, Payment, Rule
from schemas.common import money
from services.ledger import accounts, goal_progress, months, paid, progress, shift
from services.queries import owned, search


def activity(db, uid, start, end):
    first = min(start.replace(day=1), shift(end, -5))
    history = {
        shift(first, i): {
            "month": shift(first, i),
            "income": Decimal(0),
            "expense": Decimal(0),
        }
        for i in range(months(first, end) + 1)
    }
    spending = defaultdict(Decimal)
    totals = {"income": Decimal(0), "expense": Decimal(0)}

    def post(when, kind, amount, category):
        history[when.replace(day=1)][kind] += amount
        if start <= when <= end:
            totals[kind] += amount
            if kind == "expense" and amount:
                spending[category] += amount

    rows = db.execute(search(uid, first, end))
    recent = []
    for row in rows:
        post(row.date, row.kind, row.amount, row.category)
        if row.date >= start and len(recent) < 6:
            recent.append(row._mapping)
    for p in db.scalars(owned(Payment, uid).where(Payment.date.between(first, end))):
        post(p.date, "expense", p.interest, "Loan interest")
    savings = totals["income"] - totals["expense"]
    return {
        **totals,
        "savings": savings,
        "rate": money(savings * 100 / totals["income"]) if totals["income"] else None,
        "spending": dict(sorted(spending.items(), key=lambda item: -item[1])),
        "recent": recent,
        "history": list(history.values()),
    }


def overview(db, uid, start, end):
    if start > end or months(start, end) > 59:
        raise HTTPException(422, "Choose an ordered range of up to 60 calendar months")
    today = date.today()
    cash = [value for _, value in accounts(db, uid, today)]
    investments = (
        db.scalar(
            select(func.sum(Investment.valuation)).where(
                Investment.user_id == uid, Investment.investment_date <= today
            )
        )
        or 0
    )
    outstanding = sum(
        loan.outstanding_amount - paid(db, uid, loan.id)
        for loan in db.scalars(owned(Loan, uid).where(Loan.start_date <= today))
    )
    assets = investments + sum(max(0, value) for value in cash)
    liabilities = outstanding - sum(min(0, value) for value in cash)
    summary = activity(db, uid, start, end)
    budgets = [
        {
            "category": b.category,
            "amount": b.amount,
            "warning": b.warning,
            **progress(db, uid, b),
        }
        for b in db.scalars(
            owned(Budget, uid)
            .where(Budget.month == end.replace(day=1))
            .order_by(Budget.id)
        )
    ]
    goals = [
        {
            "name": g.name,
            "target": g.target_amount,
            "saved": g.current_amount,
            **goal_progress(g, today),
        }
        for g in db.scalars(owned(Goal, uid).order_by(Goal.target_date))
    ]
    upcoming = [
        {"category": r.category, "date": r.next_due, "amount": r.amount}
        for r in db.scalars(
            owned(Rule, uid)
            .where(Rule.kind == "expense")
            .order_by(Rule.next_due)
            .limit(5)
        )
    ]
    return {
        **summary,
        "assets": assets,
        "liabilities": liabilities,
        "net": assets - liabilities,
        "budgets": budgets,
        "goals": goals,
        "upcoming": upcoming,
    }
