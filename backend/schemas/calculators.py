from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .common import Amount, Input, Name, Output, Percent, Positive

Year = Literal["2025-26"]
Rating = Annotated[int, Field(ge=0, le=10)]


class Growth(Input):
    initial: Amount
    monthly: Amount
    rate: Percent
    years: int = Field(ge=1, le=50)


class TaxInput(Input):
    year: Year = "2025-26"
    salary: Amount
    otherIncome: Amount = Decimal(0)
    deduction80C: Amount = Decimal(0)
    deduction80D: Amount = Decimal(0)
    nps: Amount = Decimal(0)


class Breakdown(Output):
    standard: Decimal
    additional: Decimal
    taxable: Decimal
    slabTax: Decimal
    rebate: Decimal
    surcharge: Decimal
    relief: Decimal
    cess: Decimal
    total: Decimal


class TaxResult(Output):
    old: Breakdown
    new: Breakdown
    saving: Decimal


class SalaryInput(Input):
    year: Year = "2025-26"
    regime: Literal["new", "old"] = "new"
    ctc: Positive
    variable: Amount = Decimal(0)
    joiningBonus: Amount = Decimal(0)
    employerPF: Amount = Decimal(0)
    gratuity: Amount = Decimal(0)
    employeePF: Amount = Decimal(0)
    otherDeductions: Amount = Decimal(0)

    @model_validator(mode="after")
    def realistic(self):
        total = (
            self.variable
            + self.employerPF
            + self.gratuity
            + self.employeePF
            + self.otherDeductions
        )
        if total > self.ctc:
            raise ValueError("Components and deductions exceed recurring CTC")
        if self.ctc + self.joiningBonus >= 10**13:
            raise ValueError("Combined salary and bonus must be under 10 trillion")
        return self


class SalaryResult(Output):
    fixed: Decimal
    grossSalary: Decimal
    tax: Decimal
    annualSalary: Decimal
    monthlyIncome: Decimal
    firstYear: Decimal
    firstTax: Decimal


class EMIInput(Input):
    principal: Positive
    annualRate: Percent
    months: int | None = Field(default=None, ge=1, le=600)
    years: int | None = Field(default=None, ge=1, le=50)
    scheduleType: Literal[1, 6, 12] = 1
    extra: Amount = Decimal(0)
    lumpSum: Amount = Decimal(0)
    lumpMonth: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def duration(self):
        if (self.months is None) == (self.years is None):
            raise ValueError("Enter one duration in months or years")
        if self.lumpMonth > self.term:
            raise ValueError("Prepayment must fall within the term")
        return self

    @property
    def term(self):
        return self.months or self.years * 12


class Instalment(Output):
    label: int
    emiPaid: Decimal
    principal: Decimal
    interest: Decimal
    balance: Decimal


class LoanResult(Output):
    emi: Decimal
    totalPayment: Decimal
    totalInterest: Decimal
    months: int
    schedule: list[Instalment]


class Offer(Input):
    name: Name
    fixed: Positive
    variable: Amount = Decimal(0)
    realization: Percent = Decimal(100)
    joiningBonus: Amount = Decimal(0)
    esops: Amount = Decimal(0)
    vest: Percent = Decimal(0)
    city: Name
    arrangement: Literal["Remote", "Hybrid", "Office"]
    rent: Amount
    commute: Amount
    benefitScore: Rating
    growth: Rating
    fit: Rating

    @model_validator(mode="after")
    def combined(self):
        if self.fixed + self.variable + self.joiningBonus >= 10**13:
            raise ValueError("Combined pay must be under 10 trillion")
        return self


class Weights(Input):
    cash: Percent = Decimal(50)
    growth: Percent = Decimal(20)
    fit: Percent = Decimal(20)
    benefits: Percent = Decimal(10)

    @model_validator(mode="after")
    def balanced(self):
        if sum(self.model_dump().values()) != 100:
            raise ValueError("Weights must add up to 100%")
        return self


class OfferComparisonInput(Input):
    year: Year = "2025-26"
    offers: list[Offer] = Field(min_length=2, max_length=3)
    weights: Weights = Field(default_factory=Weights)

    @model_validator(mode="after")
    def unique_names(self):
        if len({o.name.casefold() for o in self.offers}) != len(self.offers):
            raise ValueError("Use distinct offer names")
        return self


class OfferResult(Output):
    name: str
    annual: Decimal
    first: Decimal
    vested: Decimal
    net: Decimal
    firstNet: Decimal
    available: Decimal
    points: dict[str, Decimal]
    score: Decimal


class Comparison(Output):
    offers: list[OfferResult]
    winners: list[str]
    sensitivity: dict[str, list[OfferResult]]
