from decimal import Decimal, localcontext

from schemas.calculators import (
    Breakdown,
    Comparison,
    Instalment,
    LoanResult,
    OfferResult,
    SalaryInput,
    SalaryResult,
    TaxInput,
    TaxResult,
    Weights,
)
from schemas.common import money

OLD = ((250000, 5), (500000, 20), (1000000, 30))
NEW = {
    "2025-26": (
        (
            (400000, 5),
            (800000, 10),
            (1200000, 15),
            (1600000, 20),
            (2000000, 25),
            (2400000, 30),
        ),
        1200000,
        60000,
    ),
}
SURCHARGE = ((5000000, 10), (10000000, 15), (20000000, 25), (50000000, 37))


def slabs(income, brackets):
    tax = Decimal(0)
    for lower, rate in reversed(brackets):
        if income > lower:
            tax += (Decimal(income) - lower) * rate / 100
            income = lower
    return tax


def nearest_ten(amount):
    return Decimal((int(amount) + 5) // 10 * 10)


def regime(data, new):
    brackets, limit, cap = NEW[data.year] if new else (OLD, 500000, 12500)
    standard = min(data.salary, 75000 if new else 50000)
    remaining = data.salary + data.otherIncome - standard
    allowable = (
        min(data.deduction80C, 150000)
        + min(data.deduction80D, 25000)
        + min(data.nps, 50000)
    )
    additional = 0 if new else min(remaining, allowable)
    taxable = nearest_ten(remaining - additional)
    base = slabs(taxable, brackets)
    rebate = min(base, cap) if taxable <= limit else 0
    relief = max(0, base - (taxable - limit)) if new and taxable > limit else 0
    surcharge = 0
    previous = 0
    for threshold, rate in SURCHARGE[:3] if new else SURCHARGE:
        if taxable <= threshold:
            break
        surcharge = base * rate / 100
        ceiling = (
            slabs(threshold, brackets) * (100 + previous) / 100 + taxable - threshold
        )
        relief = max(0, base + surcharge - ceiling)
        previous = rate
    subtotal = base - rebate + surcharge - relief
    cess = subtotal * 4 / 100
    return Breakdown(
        standard=standard,
        additional=additional,
        taxable=taxable,
        slabTax=base,
        rebate=rebate,
        surcharge=money(surcharge),
        relief=money(relief),
        cess=money(cess),
        total=nearest_ten(subtotal + cess),
    )


def calculate_tax(data):
    old, new = regime(data, False), regime(data, True)
    return TaxResult(old=old, new=new, saving=abs(old.total - new.total))


def calculate_ctc(data):
    gross_salary = data.ctc - data.employerPF - data.gratuity

    def tax(salary):
        taxable = TaxInput(salary=salary, deduction80C=data.employeePF, year=data.year)
        return regime(taxable, data.regime == "new").total

    yearly = tax(gross_salary)
    first_tax = tax(gross_salary + data.joiningBonus)
    before_tax = gross_salary - data.employeePF - data.otherDeductions
    annual_salary = before_tax - yearly
    return SalaryResult(
        fixed=gross_salary - data.variable,
        grossSalary=gross_salary,
        tax=yearly,
        annualSalary=annual_salary,
        monthlyIncome=money(annual_salary / 12),
        firstYear=before_tax + data.joiningBonus - first_tax,
        firstTax=first_tax,
    )


def calculate_emi(principal, annual_rate, months):
    monthly_rate = annual_rate / Decimal(1200)
    if not monthly_rate:
        return money(principal / months)
    return money(principal * monthly_rate / (1 - (1 + monthly_rate) ** -months))


def generate_schedule(data, emi):
    balance = data.principal
    schedule = []
    principal_sum = interest_sum = Decimal(0)
    for month in range(1, data.term + 1):
        interest = money(balance * data.annualRate / 1200)
        extra = data.extra + (data.lumpSum if month == data.lumpMonth else 0)
        principal_paid = min(balance, max(0, emi - interest) + extra)
        if month == data.term:
            principal_paid = balance
        balance -= principal_paid
        principal_sum += principal_paid
        interest_sum += interest
        if month % data.scheduleType == 0 or balance == 0:
            schedule.append(
                Instalment(
                    label=month,
                    emiPaid=principal_sum + interest_sum,
                    principal=principal_sum,
                    interest=interest_sum,
                    balance=balance,
                )
            )
            principal_sum = interest_sum = Decimal(0)
        if not balance:
            break
    return schedule


def calculate_loan(data):
    emi = calculate_emi(data.principal, data.annualRate, data.term)
    schedule = generate_schedule(data, emi)
    interest = sum(row.interest for row in schedule)
    return LoanResult(
        emi=emi,
        totalPayment=data.principal + interest,
        totalInterest=interest,
        months=schedule[-1].label,
        schedule=schedule,
    )


def calculate_growth(data):
    with localcontext() as ctx:
        ctx.prec = 50
        balance = data.initial
        for _ in range(data.years * 12):
            balance = balance * (1 + data.rate / 1200) + data.monthly
        invested = data.initial + data.monthly * data.years * 12
        return {
            "value": money(balance),
            "invested": invested,
            "gain": money(balance - invested),
        }


def calculate_offer(offer, year, rent_factor, bonus):
    annual = offer.fixed + money(
        offer.variable * (offer.realization if bonus is None else bonus) / 100
    )
    salary = calculate_ctc(
        SalaryInput(year=year, ctc=annual, joiningBonus=offer.joiningBonus)
    )
    available = salary.annualSalary - 12 * (
        money(offer.rent * rent_factor / 100) + offer.commute
    )
    return OfferResult(
        name=offer.name,
        annual=annual,
        first=annual + offer.joiningBonus,
        vested=money(offer.esops * offer.vest / 100),
        net=salary.annualSalary,
        firstNet=salary.firstYear,
        available=available,
        points={},
        score=0,
    )


def rank(data, rent_factor=100, bonus=None, weights=None):
    weights = weights or data.weights
    rows = [calculate_offer(o, data.year, rent_factor, bonus) for o in data.offers]
    scale = max(1, max(abs(r.available) for r in rows))
    for row, o in zip(rows, data.offers, strict=True):
        row.points = {
            "cash": money(weights.cash * (1 + row.available / scale) / 2),
            "growth": money(weights.growth * o.growth / 10),
            "fit": money(weights.fit * o.fit / 10),
            "benefits": money(weights.benefits * o.benefitScore / 10),
        }
        row.score = sum(row.points.values())
    return rows


def compare_offers(data):
    rows = rank(data)
    best = max(r.score for r in rows)
    return Comparison(
        offers=rows,
        winners=[r.name for r in rows if r.score == best],
        sensitivity={
            "Rent +20%": rank(data, rent_factor=120),
            "No variable pay": rank(data, bonus=0),
            "Full variable pay": rank(data, bonus=100),
            "Growth priority": rank(
                data, weights=Weights(cash=25, growth=50, fit=15, benefits=10)
            ),
        },
    )
