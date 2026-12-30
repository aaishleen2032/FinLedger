import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "001"
down_revision = None


def money(name, **kw):
    return sa.Column(name, sa.Numeric(18, 2), nullable=False, **kw)


def timestamp():
    return sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    )


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("last_name", sa.String(), nullable=False, server_default=""),
        sa.Column("username", sa.String(), nullable=False),
        sa.Column("bio", sa.String(), nullable=False, server_default=""),
        sa.Column("avatar", sa.LargeBinary()),
        sa.Column("avatar_version", sa.String()),
        sa.Column("currency", sa.String(), nullable=False, server_default="INR"),
        sa.Column(
            "inr_per_unit", sa.Numeric(12, 4), nullable=False, server_default="1"
        ),
        sa.Column("appearance", sa.String(), nullable=False, server_default="system"),
        sa.Column(
            "dashboard_range", sa.String(), nullable=False, server_default="Month"
        ),
        sa.Column(
            "budget_warnings", sa.Boolean(), nullable=False, server_default=sa.true()
        ),
        sa.Column(
            "notifications", sa.Boolean(), nullable=False, server_default=sa.true()
        ),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("hashed_password", sa.String(), nullable=False),
        sa.Column("demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        timestamp(),
        sa.CheckConstraint("inr_per_unit>0", name="ck_rate"),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index(
        "uq_users_normalized", "users", [sa.text("lower(email)")], unique=True
    )
    op.create_index("uq_username", "users", [sa.text("lower(username)")], unique=True)

    op.create_table(
        "sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("digest", sa.String(), nullable=False, unique=True),
        sa.Column("expires", sa.DateTime(timezone=True), nullable=False),
        timestamp(),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index("ix_sessions_expires", "sessions", ["expires"])

    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        money("opening"),
        timestamp(),
        sa.UniqueConstraint("user_id", "name"),
        sa.CheckConstraint("kind in ('Bank','Cash','Savings','Credit')"),
    )
    op.create_index("ix_accounts_user_id", "accounts", ["user_id"])

    op.create_table(
        "rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        money("amount"),
        sa.Column(
            "account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False
        ),
        sa.Column("next_due", sa.Date(), nullable=False),
        sa.Column("anchor", sa.Integer(), nullable=False),
        sa.Column("frequency", sa.String(), nullable=False),
        timestamp(),
        sa.CheckConstraint("amount>0 and anchor between 1 and 31"),
    )
    op.create_index("ix_rules_user_id", "rules", ["user_id"])
    op.create_index("ix_rule_due", "rules", ["user_id", "next_due"])

    for table, cat_col, date_col, desc_col, ck, idx in (
        (
            "incomes",
            "source",
            "income_date",
            "notes",
            "ck_income_amount",
            "ix_income_period",
        ),
        (
            "expenses",
            "category",
            "expense_date",
            "description",
            "ck_expense_amount",
            "ix_expense_period",
        ),
    ):
        op.create_table(
            table,
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
            ),
            sa.Column(
                "account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False
            ),
            sa.Column(cat_col, sa.String(), nullable=False),
            money("amount"),
            sa.Column(date_col, sa.Date(), nullable=False),
            sa.Column(desc_col, sa.String()),
            sa.Column("method", sa.String(), nullable=False, server_default="Other"),
            sa.Column(
                "rule_id", sa.Integer(), sa.ForeignKey("rules.id", ondelete="SET NULL")
            ),
            sa.Column("occurrence", sa.Date()),
            sa.Column("fingerprint", sa.String()),
            timestamp(),
            sa.CheckConstraint("amount > 0", name=ck),
            sa.UniqueConstraint("rule_id", "occurrence"),
            sa.UniqueConstraint("user_id", "fingerprint"),
        )
        op.create_index(f"ix_{table}_id", table, ["id"])
        op.create_index(f"ix_{table}_user_id", table, ["user_id"])
        op.create_index(idx, table, ["user_id", date_col])

    op.create_table(
        "transfers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column(
            "account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False
        ),
        sa.Column(
            "destination_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False
        ),
        money("amount"),
        sa.Column("date", sa.Date(), nullable=False),
        timestamp(),
        sa.CheckConstraint("account_id <> destination_id AND amount > 0"),
    )
    op.create_index("ix_transfers_user_id", "transfers", ["user_id"])

    op.create_table(
        "budgets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        money("amount"),
        sa.Column("warning", sa.Integer(), nullable=False),
        timestamp(),
        sa.CheckConstraint(
            "amount > 0 and warning between 1 and 100 and extract(day from month)=1"
        ),
    )
    op.create_index("ix_budgets_user_id", "budgets", ["user_id"])
    op.create_index(
        "uq_budget",
        "budgets",
        ["user_id", "month", sa.text("lower(category)")],
        unique=True,
    )

    op.create_table(
        "investments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("investment_type", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        money("amount"),
        sa.Column("investment_date", sa.Date(), nullable=False),
        money("valuation"),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("accounts.id")),
        timestamp(),
        sa.CheckConstraint("amount>0 and valuation>=0", name="ck_investment"),
    )
    op.create_index("ix_investments_id", "investments", ["id"])
    op.create_index("ix_investments_user_id", "investments", ["user_id"])

    op.create_table(
        "financial_goals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        money("target_amount"),
        money("current_amount"),
        sa.Column("target_date", sa.Date(), nullable=False),
        timestamp(),
        sa.CheckConstraint("target_amount>0 and current_amount>=0", name="ck_goal"),
    )
    op.create_index("ix_financial_goals_id", "financial_goals", ["id"])
    op.create_index("ix_financial_goals_user_id", "financial_goals", ["user_id"])

    op.create_table(
        "loans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("loan_type", sa.String(), nullable=False),
        money("principal_amount"),
        money("outstanding_amount"),
        money("interest_rate"),
        money("emi"),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        timestamp(),
        sa.CheckConstraint(
            "principal_amount>0 and interest_rate>=0 and outstanding_amount>=0",
            name="ck_loan",
        ),
    )
    op.create_index("ix_loans_id", "loans", ["id"])
    op.create_index("ix_loans_user_id", "loans", ["user_id"])

    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id"), nullable=False),
        sa.Column(
            "account_id", sa.Integer(), sa.ForeignKey("accounts.id"), nullable=False
        ),
        money("principal"),
        money("interest"),
        sa.Column("date", sa.Date(), nullable=False),
        timestamp(),
        sa.CheckConstraint("principal>=0 AND interest>=0 AND principal+interest>0"),
    )
    op.create_index("ix_payments_user_id", "payments", ["user_id"])
    op.create_index("ix_payment_loan", "payments", ["user_id", "loan_id"])

    op.create_table(
        "scenarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("inputs", postgresql.JSONB(), nullable=False),
        timestamp(),
    )
    op.create_index("ix_scenarios_user_id", "scenarios", ["user_id"])


def downgrade():
    for table in (
        "scenarios",
        "payments",
        "loans",
        "financial_goals",
        "investments",
        "budgets",
        "transfers",
        "expenses",
        "incomes",
        "rules",
        "accounts",
        "sessions",
        "users",
    ):
        op.drop_table(table)
