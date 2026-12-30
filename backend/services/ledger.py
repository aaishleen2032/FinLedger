from calendar import monthrange
from datetime import date, timedelta
from decimal import ROUND_CEILING, Decimal

from fastapi import HTTPException
from sqlalchemy import func, select

from models import (
    Account,
    Expense,
    Income,
    Investment,
    Loan,
    Payment,
    Rule,
    Transfer,
)
from schemas.common import money
from services.calculators import calculate_emi
from services.queries import POSTINGS, find, owned


def months(a, b):
    return (b.year - a.year) * 12 + b.month - a.month


def shift(day, step, anchor=1):
    year, month = divmod(day.year * 12 + day.month - 1 + step, 12)
    return date(year, month + 1, min(anchor, monthrange(year, month + 1)[1]))


def run_rules(db, uid, today):
    count = 0
    for rule in db.scalars(
        owned(Rule, uid).where(Rule.next_due <= today).with_for_update()
    ):
        model = POSTINGS[rule.kind]
        while rule.next_due <= today:
            due = rule.next_due
            db.add(
                model(
                    user_id=uid,
                    rule_id=rule.id,
                    occurrence=due,
                    date=due,
                    category=rule.category,
                    amount=rule.amount,
                    account_id=rule.account_id,
                    description="Recurring",
                    method="Scheduled",
                )
            )
            count += 1
            rule.next_due = (
                due + timedelta(days=7)
                if rule.frequency == "Weekly"
                else shift(due, 1 if rule.frequency == "Monthly" else 12, rule.anchor)
            )
    return count


def paid(db, uid, loan_id, exclude=None):
    query = select(func.sum(Payment.principal)).where(
        Payment.user_id == uid, Payment.loan_id == loan_id
    )
    if exclude:
        query = query.where(Payment.id != exclude)
    return db.scalar(query) or Decimal(0)


def prepare(db, uid, model, data, existing=None):
    values = data.model_dump()
    for key in ("account_id", "destination_id"):
        if values.get(key):
            find(db, Account, uid, values[key])
    if model is Rule:
        if existing and data.next_due < existing.next_due:
            raise HTTPException(422, "Next date cannot precede the saved schedule")
        values["anchor"] = (
            existing.anchor
            if existing and existing.next_due == data.next_due
            else data.next_due.day
        )
    if model is Loan:
        if existing and paid(db, uid, existing.id) > data.outstanding_amount:
            raise HTTPException(
                422, "Opening debt cannot be lower than recorded principal paid"
            )
        if existing and db.scalar(
            select(Payment.id)
            .where(
                Payment.user_id == uid,
                Payment.loan_id == existing.id,
                Payment.date < data.start_date,
            )
            .limit(1)
        ):
            raise HTTPException(422, "Start date must precede recorded repayments")
        values["emi"] = calculate_emi(
            data.principal_amount,
            data.interest_rate,
            months(data.start_date, data.end_date),
        )
    if model is Payment:
        loan = find(db, Loan, uid, data.loan_id, True)
        if data.date < loan.start_date or data.date > date.today():
            raise HTTPException(
                422, "Record repayments between the loan start and today"
            )
        if (
            paid(db, uid, loan.id, existing.id if existing else None) + data.principal
            > loan.outstanding_amount
        ):
            raise HTTPException(422, "Principal exceeds outstanding debt")
    return values


def accounts(db, uid, today):
    items = db.scalars(owned(Account, uid).order_by(Account.id)).all()
    amounts = {a.id: a.opening for a in items}
    for model, key, amount, when in [
        (Income, Income.account_id, Income.amount, Income.date),
        (Expense, Expense.account_id, -Expense.amount, Expense.date),
        (Transfer, Transfer.account_id, -Transfer.amount, Transfer.date),
        (Transfer, Transfer.destination_id, Transfer.amount, Transfer.date),
        (
            Investment,
            Investment.account_id,
            -Investment.amount,
            Investment.investment_date,
        ),
        (
            Payment,
            Payment.account_id,
            -Payment.principal - Payment.interest,
            Payment.date,
        ),
    ]:
        query = (
            select(key, func.sum(amount))
            .where(model.user_id == uid, when <= today)
            .group_by(key)
        )
        for account_id, total in db.execute(query):
            if account_id in amounts:
                amounts[account_id] += total
    return [(a, amounts[a.id]) for a in items]


def progress(db, uid, budget):
    start = budget.month

    def spent(model, amount):
        return select(func.sum(amount)).where(
            model.user_id == uid, model.date >= start, model.date < shift(start, 1)
        )

    total = db.scalar(
        spent(Expense, Expense.amount).where(
            func.lower(Expense.category) == budget.category.lower()
        )
    ) or Decimal(0)
    if budget.category.lower() == "loan interest":
        total += db.scalar(spent(Payment, Payment.interest)) or 0
    return {
        "spent": total,
        "remaining": budget.amount - total,
        "utilization": money(total * 100 / budget.amount),
    }


def goal_progress(goal, today):
    remaining = max(Decimal(0), goal.target_amount - goal.current_amount)
    months_left = max(1, months(today, goal.target_date))
    return {
        "progress": money(goal.current_amount * 100 / goal.target_amount),
        "monthly": (remaining / months_left).quantize(
            Decimal(".01"), rounding=ROUND_CEILING
        ),
    }
