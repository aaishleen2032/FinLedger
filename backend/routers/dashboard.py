from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter
from sqlalchemy import func, select

from config import DEMO
from models import Budget, User
from schemas.common import Output
from schemas.ledger import Day, TransactionRow
from services.dashboard import activity, overview
from services.ledger import shift
from utils.security import DB, Viewer

router = APIRouter(tags=["Insights"])


class Month(Output):
    month: date
    income: Decimal
    expense: Decimal


@router.get("/demo/preview")
def preview(db: DB) -> list[Month]:
    if not DEMO:
        return []
    uid = db.scalar(select(User.id).where(User.demo.is_(True)))
    if uid is None:
        return []
    month = db.scalar(select(func.max(Budget.month)).where(Budget.user_id == uid))
    if not month:
        return []
    end = shift(month, 1) - timedelta(days=1)
    return activity(db, uid, month, end)["history"]


class Dashboard(Output):
    income: Decimal
    expense: Decimal
    savings: Decimal
    rate: Decimal | None
    assets: Decimal
    liabilities: Decimal
    net: Decimal
    spending: dict[str, Decimal]
    recent: list[TransactionRow]
    history: list[Month]
    budgets: list[dict]
    goals: list[dict]
    upcoming: list[dict]


@router.get("/dashboard")
def dashboard(db: DB, user: Viewer, start: Day, end: Day) -> Dashboard:
    return Dashboard(**overview(db, user.id, start, end))
