import argparse
import secrets
from datetime import date, timedelta
from decimal import Decimal
from random import Random

from sqlalchemy import select

from database import SessionLocal
from models import (
    Account,
    Budget,
    Expense,
    Goal,
    Income,
    Investment,
    Loan,
    Payment,
    Rule,
    Transfer,
    User,
)
from services.calculators import calculate_emi
from services.ledger import shift


def seed(db, today):
    if db.scalar(select(User).where(User.demo)):
        return
    user = User(
        first_name="Demo",
        last_name="workspace",
        username="demo_" + secrets.token_hex(4),
        email="demo@finledger.invalid",
        hashed_password="!",
        demo=True,
    )
    db.add(user)
    db.flush()

    def add(model, **values):
        row = model(user_id=user.id, **values)
        db.add(row)
        return row

    bank = add(Account, kind="Bank", name="Everyday account", opening=48500)
    savings = add(Account, kind="Savings", name="Reserve", opening=120000)
    add(Account, kind="Credit", name="Travel card", opening=-8200)
    db.flush()
    rng = Random(2032)
    for i in range(-15, 1):
        start = shift(today, i)
        salary = 92000 + (i + 15) // 6 * 8500 + rng.randrange(1000, 9000, 500)
        add(
            Income,
            category="Salary",
            account_id=bank.id,
            date=start,
            amount=salary,
            method="Bank",
            description="Monthly pay",
        )
        if i % 3 == 0:
            add(
                Income,
                category="Freelance",
                account_id=bank.id,
                date=start,
                amount=15500,
                method="Bank",
                description="Design project",
            )
        add(
            Transfer,
            account_id=bank.id,
            destination_id=savings.id,
            amount=10000,
            date=start,
        )
        for category, limit in [
            ("Housing", 33000),
            ("Groceries", 12000),
            ("Transport", 8000),
            ("Dining", 5000),
        ]:
            add(Budget, category=category, month=start, amount=limit, warning=80)
        for day, category, description, amount in [
            (1, "Housing", "Apartment rent", 26000),
            (1, "Groceries", "Fresh market", 3250),
            (2, "Transport", "Metro pass", 2300),
            (4, "Utilities", "Broadband", 1199),
            (6, "Dining", "Café lunch", 900),
            (8, "Groceries", "Weekly essentials", 2400),
            (11, "Transport", "Cab rides", 1600),
            (13, "Shopping", "Home supplies", 3900),
            (16, "Utilities", "Electricity", 2100),
            (19, "Dining", "Dinner out", 2100),
            (21, "Groceries", "Supermarket", 2750),
            (23, "Health", "Pharmacy", 960),
            (25, "Shopping", "Books", 1450),
            (27, "Transport", "Fuel", 2100),
            (28, "Dining", "Coffee shop", 650),
        ]:
            when = start.replace(day=day)
            if when <= today:
                add(
                    Expense,
                    category=category,
                    account_id=bank.id,
                    date=when,
                    amount=amount
                    if category == "Housing"
                    else rng.randint(amount // 2, amount * 2),
                    method="Bank" if day == 1 else "UPI",
                    description=description,
                )
    for name, kind, cost, value in [
        ("Broad market fund", "Equity", 180000, 197320),
        ("Term deposit", "Fixed income", 98000, 102670),
        ("Gold fund", "Gold", 52000, 56800),
    ]:
        add(
            Investment,
            name=name,
            investment_type=kind,
            investment_date=shift(today, -9),
            amount=cost,
            valuation=value,
            account_id=bank.id,
        )
    for name, saved, target, term in [
        ("Emergency reserve", 164000, 240000, 8),
        ("Home deposit", 275000, 900000, 36),
        ("Travel fund", 42000, 80000, 6),
    ]:
        add(
            Goal,
            name=name,
            current_amount=saved,
            target_amount=target,
            target_date=shift(today, term),
        )
    for i, (category, amount) in enumerate(
        [
            ("Housing", 26000),
            ("Broadband", 1199),
            ("Insurance", 2100),
            ("Salary", 109000),
        ]
    ):
        due = today + timedelta(days=i * 3 + 2)
        add(
            Rule,
            kind="income" if category == "Salary" else "expense",
            category=category,
            account_id=bank.id,
            amount=amount,
            next_due=due,
            anchor=due.day,
            frequency="Monthly",
        )
    loan = add(
        Loan,
        name="Education loan",
        loan_type="Education",
        principal_amount=300000,
        outstanding_amount=190000,
        interest_rate=8,
        emi=calculate_emi(Decimal(300000), Decimal(8), 48),
        start_date=shift(today, -20),
        end_date=shift(today, 28),
    )
    db.flush()
    add(
        Payment,
        loan_id=loan.id,
        account_id=bank.id,
        date=shift(today, -1),
        principal=5600,
        interest=1266,
    )
    db.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    with SessionLocal() as db:
        seed(db, parser.parse_args().as_of)
