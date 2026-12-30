from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import deferred, relationship

from database import Base

Money = Numeric(18, 2)


class Timestamp:
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Owned(Timestamp):
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)


class Posting(Owned):
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    amount = Column(Money, nullable=False)
    method = Column(String, nullable=False, server_default="Other")
    rule_id = Column(Integer, ForeignKey("rules.id", ondelete="SET NULL"))
    occurrence = Column(Date)
    fingerprint = Column(String)


class User(Timestamp, Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    first_name = Column("name", String, nullable=False)
    last_name = Column(String, nullable=False, server_default="")
    username = Column(String, nullable=False)
    bio = Column(String, nullable=False, server_default="")
    avatar = deferred(Column(LargeBinary))
    avatar_version = Column(String)
    currency = Column(String, nullable=False, server_default="INR")
    inr_per_unit = Column(Numeric(12, 4), nullable=False, server_default="1")
    appearance = Column(String, nullable=False, server_default="system")
    dashboard_range = Column(String, nullable=False, server_default="Month")
    budget_warnings = Column(Boolean, nullable=False, server_default="true")
    notifications = Column(Boolean, nullable=False, server_default="true")
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    demo = Column(Boolean, nullable=False, server_default="false")

    incomes = relationship("Income", back_populates="user")
    expenses = relationship("Expense", back_populates="user")
    investments = relationship("Investment", back_populates="user")
    loans = relationship("Loan", back_populates="user")
    goals = relationship("Goal", back_populates="user")

    @property
    def name(self):
        return f"{self.first_name} {self.last_name}".strip()

    __table_args__ = (
        Index("uq_username", func.lower(username), unique=True),
        CheckConstraint("inr_per_unit>0", name="ck_rate"),
        Index("uq_users_normalized", func.lower(email), unique=True),
    )


class SessionToken(Owned, Base):
    __tablename__ = "sessions"
    digest = Column(String, unique=True, nullable=False)
    expires = Column(DateTime(timezone=True), nullable=False, index=True)


class Account(Owned, Base):
    __tablename__ = "accounts"
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False)
    opening = Column(Money, nullable=False)
    __table_args__ = (
        UniqueConstraint("user_id", "name"),
        CheckConstraint("kind in ('Bank','Cash','Savings','Credit')"),
    )


class Income(Posting, Base):
    __tablename__ = "incomes"
    id = Column(Integer, primary_key=True, index=True)
    category = Column("source", String, nullable=False)
    date = Column("income_date", Date, nullable=False)
    description = Column("notes", String)
    user = relationship("User", back_populates="incomes")
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_income_amount"),
        Index("ix_income_period", "user_id", "income_date"),
        UniqueConstraint("rule_id", "occurrence"),
        UniqueConstraint("user_id", "fingerprint"),
    )


class Expense(Posting, Base):
    __tablename__ = "expenses"
    id = Column(Integer, primary_key=True, index=True)
    category = Column("category", String, nullable=False)
    date = Column("expense_date", Date, nullable=False)
    description = Column("description", String)
    user = relationship("User", back_populates="expenses")
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_expense_amount"),
        Index("ix_expense_period", "user_id", "expense_date"),
        UniqueConstraint("rule_id", "occurrence"),
        UniqueConstraint("user_id", "fingerprint"),
    )


class Transfer(Owned, Base):
    __tablename__ = "transfers"
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    destination_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    amount = Column(Money, nullable=False)
    date = Column(Date, nullable=False)
    __table_args__ = (CheckConstraint("account_id <> destination_id AND amount > 0"),)


class Budget(Owned, Base):
    __tablename__ = "budgets"
    month = Column(Date, nullable=False)
    category = Column(String, nullable=False)
    amount = Column(Money, nullable=False)
    warning = Column(Integer, nullable=False)
    __table_args__ = (
        Index("uq_budget", "user_id", "month", func.lower(category), unique=True),
        CheckConstraint(
            "amount > 0 and warning between 1 and 100 and extract(day from month)=1"
        ),
    )


class Rule(Owned, Base):
    __tablename__ = "rules"
    kind = Column(String, nullable=False)
    category = Column(String, nullable=False)
    amount = Column(Money, nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    next_due = Column(Date, nullable=False)
    anchor = Column(Integer, nullable=False)
    frequency = Column(String, nullable=False)
    __table_args__ = (CheckConstraint("amount>0 and anchor between 1 and 31"),)


class Investment(Timestamp, Base):
    __tablename__ = "investments"
    id = Column(Integer, primary_key=True, index=True)
    investment_type = Column(String, nullable=False)
    name = Column(String, nullable=False)
    amount = Column(Money, nullable=False)
    investment_date = Column(Date, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    valuation = Column(Money, nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"))
    user = relationship("User", back_populates="investments")
    __table_args__ = (
        CheckConstraint("amount>0 and valuation>=0", name="ck_investment"),
    )


class Goal(Timestamp, Base):
    __tablename__ = "financial_goals"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    name = Column(String, nullable=False)
    target_amount = Column(Money, nullable=False)
    current_amount = Column(Money, nullable=False)
    target_date = Column(Date, nullable=False)
    user = relationship("User", back_populates="goals")
    __table_args__ = (
        CheckConstraint("target_amount>0 and current_amount>=0", name="ck_goal"),
    )


class Loan(Timestamp, Base):
    __tablename__ = "loans"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    name = Column(String, nullable=False)
    loan_type = Column(String, nullable=False)
    principal_amount = Column(Money, nullable=False)
    outstanding_amount = Column(Money, nullable=False)
    interest_rate = Column(Money, nullable=False)
    emi = Column(Money, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    user = relationship("User", back_populates="loans")
    __table_args__ = (
        CheckConstraint(
            "principal_amount>0 and interest_rate>=0 and outstanding_amount>=0",
            name="ck_loan",
        ),
    )


class Payment(Owned, Base):
    __tablename__ = "payments"
    loan_id = Column(Integer, ForeignKey("loans.id"), nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    principal = Column(Money, nullable=False)
    interest = Column(Money, nullable=False)
    date = Column(Date, nullable=False)
    __table_args__ = (
        CheckConstraint("principal>=0 AND interest>=0 AND principal+interest>0"),
    )


class Scenario(Owned, Base):
    __tablename__ = "scenarios"
    kind = Column(String, nullable=False)
    name = Column(String, nullable=False)
    inputs = Column(JSONB, nullable=False)


Index("ix_payment_loan", Payment.user_id, Payment.loan_id)
Index("ix_rule_due", Rule.user_id, Rule.next_due)
