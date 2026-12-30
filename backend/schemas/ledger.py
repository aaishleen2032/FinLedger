from datetime import date as Date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .calculators import EMIInput, Growth, OfferComparisonInput, SalaryInput, TaxInput
from .common import Amount, Id, Input, Name, Output, Percent, Positive

Kind = Literal["income", "expense"]
Day = Annotated[Date, Field(ge=Date(1900, 1, 1), le=Date(2199, 12, 31))]


class Transaction(Input):
    account_id: Id
    date: Day
    category: Name
    amount: Positive
    method: Name = "Other"
    description: str = Field(default="", max_length=300, pattern=r"^[^\x00]*$")


class TransactionRow(Output):
    id: int
    account_id: int
    date: Date
    category: str
    amount: Decimal
    method: str
    description: str | None
    kind: Kind


class Page(Output):
    items: list[TransactionRow]
    total: int
    categories: list[str]


class AccountInput(Input):
    name: Name
    kind: Literal["Bank", "Cash", "Credit", "Savings"]
    opening: Decimal = Field(max_digits=15, decimal_places=2)


class TransferInput(Input):
    account_id: Id
    destination_id: Id
    amount: Positive
    date: Day

    @model_validator(mode="after")
    def different(self):
        if self.destination_id == self.account_id:
            raise ValueError("Select two different accounts")
        return self


class BudgetInput(Input):
    category: Name
    amount: Positive
    warning: int = Field(ge=1, le=100)
    month: Day

    @model_validator(mode="after")
    def first(self):
        self.month = self.month.replace(day=1)
        return self


class RuleInput(Input):
    kind: Kind
    category: Name
    account_id: Id
    amount: Positive
    next_due: Day
    frequency: Literal["Weekly", "Monthly", "Yearly"]


class InvestmentInput(Input):
    account_id: Id | None = None
    name: Name
    investment_type: Name
    amount: Positive
    valuation: Amount
    investment_date: Day


class GoalInput(Input):
    name: Name
    target_amount: Positive
    current_amount: Amount
    target_date: Day


class LoanInput(Input):
    name: Name
    loan_type: Name
    principal_amount: Positive
    outstanding_amount: Amount
    interest_rate: Percent
    start_date: Day
    end_date: Day

    @model_validator(mode="after")
    def valid(self):
        months = (
            (self.end_date.year - self.start_date.year) * 12
            + self.end_date.month
            - self.start_date.month
        )
        if not 1 <= months <= 600 or self.outstanding_amount > self.principal_amount:
            raise ValueError(
                "Use 1–600 months and opening debt no greater than principal"
            )
        return self


class PaymentInput(Input):
    account_id: Id
    loan_id: Id
    principal: Amount
    interest: Amount
    date: Day

    @model_validator(mode="after")
    def positive(self):
        if self.principal + self.interest <= 0:
            raise ValueError("Enter an actual repayment")
        return self


class ScenarioInput(Input):
    name: Name
    kind: Literal["emi", "tax", "ctc", "offer", "growth"]
    inputs: dict

    @model_validator(mode="after")
    def validate_inputs(self):
        schema = {
            "emi": EMIInput,
            "tax": TaxInput,
            "ctc": SalaryInput,
            "offer": OfferComparisonInput,
            "growth": Growth,
        }[self.kind]
        self.inputs = schema.model_validate(self.inputs).model_dump(
            mode="json", exclude_none=True
        )
        return self


class ImportInput(Input):
    content: str = Field(min_length=1, max_length=500000)
    account_id: Id
    mapping: dict[
        Literal["date", "kind", "category", "amount", "method", "description"], Name
    ] = Field(default_factory=dict)


class ImportResult(Output):
    columns: list[str]
    preview: list[dict]
    errors: list[dict]
    count: int
    committed: bool = False
