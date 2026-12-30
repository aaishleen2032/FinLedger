from decimal import Decimal as D

import pytest
from pydantic import ValidationError

from schemas.calculators import EMIInput, OfferComparisonInput, SalaryInput, TaxInput
from services.calculators import (
    NEW,
    OLD,
    calculate_ctc,
    calculate_loan,
    calculate_tax,
    compare_offers,
    slabs,
)


@pytest.mark.parametrize(
    "year,bounds",
    [
        ("old", [(250000, 0, 5), (500000, 12500, 20), (1000000, 112500, 30)]),
        (
            "2025-26",
            [
                (400000, 0, 5),
                (800000, 20000, 10),
                (1200000, 60000, 15),
                (1600000, 120000, 20),
                (2000000, 200000, 25),
                (2400000, 300000, 30),
            ],
        ),
    ],
)
def test_brackets(year, bounds):
    rates = OLD if year == "old" else NEW[year][0]
    prior = 0
    for threshold, tax, rate in bounds:
        assert slabs(threshold, rates) == tax
        assert slabs(threshold + 100, rates) == tax + rate
        assert slabs(threshold - 100, rates) == tax - prior
        prior = rate


@pytest.mark.parametrize("year,limit,rebate", [("2025-26", 1200000, 60000)])
def test_relief(year, limit, rebate):
    def tax(x):
        return calculate_tax(TaxInput(year=year, salary=x + 75000)).new

    assert tax(limit).rebate == rebate
    assert tax(limit - 10).total == 0
    assert tax(limit + 1000).total == 1040
    assert tax(limit + 1000).relief > 0


def test_old_and_caps():
    assert calculate_tax(TaxInput(salary=550000)).old.total == 0
    assert calculate_tax(TaxInput(salary=550010)).old.total == 13000
    r = calculate_tax(
        TaxInput(
            salary=20000,
            otherIncome=1000000,
            deduction80C=160000,
            deduction80D=40000,
            nps=90000,
        )
    )
    assert r.old.additional == 225000 and r.old.standard == 20000
    assert r.new.taxable == 1000000 and r.new.additional == 0
    assert calculate_tax(TaxInput(salary=0, otherIncome=10000)).new.standard == 0


@pytest.mark.parametrize(
    "threshold,rate", [(5000000, 10), (10000000, 15), (20000000, 25), (50000000, 37)]
)
def test_surcharge(threshold, rate):
    r = calculate_tax(TaxInput(salary=0, otherIncome=threshold + 1000))
    at = calculate_tax(TaxInput(salary=0, otherIncome=threshold))
    assert r.old.surcharge == r.old.slabTax * rate / 100
    assert r.new.surcharge == r.new.slabTax * min(rate, 25) / 100
    assert r.old.total - at.old.total == 1040 and r.old.relief > 0
    if rate < 37:
        assert r.new.total - at.new.total == 1040


@pytest.mark.parametrize(
    "bad",
    [
        {"salary": -1},
        {"salary": "NaN"},
        {"salary": 0, "deduction80D": -1},
        {"salary": 1, "year": "2024-25"},
        {"salary": 1, "year": "2029-30"},
        {"salary": 1, "nps": "0.001"},
    ],
)
def test_invalid_tax(bad):
    with pytest.raises(ValidationError):
        TaxInput(**bad)


def test_salary():
    r = calculate_ctc(
        SalaryInput(
            ctc=1550000,
            variable=100000,
            joiningBonus=200000,
            employerPF=30000,
            gratuity=20000,
            employeePF=22000,
            otherDeductions=8000,
        )
    )
    assert r.fixed == 1400000
    assert r.tax == calculate_tax(TaxInput(salary=1500000)).new.total
    assert r.annualSalary == 1470000 - r.tax
    assert r.firstYear == 1670000 - calculate_tax(TaxInput(salary=1700000)).new.total
    with pytest.raises(ValidationError):
        SalaryInput(ctc=1, variable=2)


@pytest.mark.parametrize("step", [1, 6, 12])
@pytest.mark.parametrize("rate", [0, "8.35"])
def test_schedule(step, rate):
    r = calculate_loan(
        EMIInput(principal=100000, annualRate=rate, months=17, scheduleType=step)
    )
    assert r.schedule[-1].balance == 0
    assert sum(x.emiPaid for x in r.schedule) == r.totalPayment
    assert sum(x.principal for x in r.schedule) == 100000
    assert len(r.schedule) == (17 + step - 1) // step
    if not rate:
        assert r.totalInterest == 0
    early = calculate_loan(
        EMIInput(
            principal=100000,
            annualRate=rate,
            months=17,
            extra=500,
            lumpMonth=2,
            lumpSum=200000,
        )
    )
    assert early.months == 2 and early.totalPayment <= r.totalPayment


@pytest.mark.parametrize("principal,rate,months", [(0, 1, 12), (1, -1, 12), (1, 1, 0)])
def test_invalid_emi(principal, rate, months):
    with pytest.raises(ValidationError):
        EMIInput(principal=principal, annualRate=rate, months=months)


def test_offers():
    base = {
        "fixed": 900000,
        "variable": 100000,
        "realization": 50,
        "joiningBonus": 50000,
        "esops": 1000000,
        "vest": 25,
        "city": "Remote",
        "arrangement": "Remote",
        "rent": 5000,
        "commute": 0,
        "benefitScore": 5,
        "growth": 8,
        "fit": 8,
    }
    offers = [dict(base, name=n) for n in "ABC"]
    result = compare_offers(OfferComparisonInput(offers=offers))
    assert len(result.winners) == 3
    a = result.offers[0]
    assert (a.annual, a.first, a.vested) == (950000, 1000000, 250000)
    assert a.available == 890000
    assert result.sensitivity["Rent +20%"][0].available == 878000
    assert result.sensitivity["No variable pay"][0].available == 840000
    assert sum(a.points.values()) == a.score
    with pytest.raises(ValidationError):
        OfferComparisonInput(offers=offers, weights={"cash": D(75)})
