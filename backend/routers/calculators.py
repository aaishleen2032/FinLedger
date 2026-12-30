from decimal import Decimal

from fastapi import APIRouter

from schemas.calculators import (
    Comparison,
    EMIInput,
    Growth,
    LoanResult,
    OfferComparisonInput,
    SalaryInput,
    SalaryResult,
    TaxInput,
    TaxResult,
)
from services.calculators import (
    calculate_ctc,
    calculate_growth,
    calculate_loan,
    calculate_tax,
    compare_offers,
)

router = APIRouter(tags=["Calculators"])


@router.post("/calculate-ctc")
def ctc(data: SalaryInput) -> SalaryResult:
    return calculate_ctc(data)


@router.post("/calculate-emi")
def emi(data: EMIInput) -> LoanResult:
    return calculate_loan(data)


@router.post("/calculate-growth")
def growth(data: Growth) -> dict[str, Decimal]:
    return calculate_growth(data)


@router.post("/calculate-tax")
def tax(data: TaxInput) -> TaxResult:
    return calculate_tax(data)


@router.post("/compare-offers")
def offers(data: OfferComparisonInput) -> Comparison:
    return compare_offers(data)
